// A streaming proxy: enforce the same body cap before forwarding multipart data.
export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';
const LIMIT = 27_000_000;

async function proxy(request: Request, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  if (path.some(part => part === '..' || part === '.' || /[\\/]/.test(part))) {
    return Response.json({ detail: 'Invalid API path.' }, { status: 400 });
  }
  const declared = request.headers.get('content-length');
  if (declared && (!/^\d+$/.test(declared) || Number(declared) > LIMIT)) {
    return Response.json({ detail: 'Request exceeds 27 MB limit.' }, { status: 413 });
  }
  const controller = new AbortController();
  const abort = () => controller.abort();
  request.signal.addEventListener('abort', abort, { once: true });
  let size = 0;
  let failure = 0;
  const bodyTimer = request.body ? setTimeout(() => {
    failure = 408;
    controller.abort();
  }, 60_000) : undefined;
  const reader = request.body?.getReader();
  const body = reader ? new ReadableStream<Uint8Array>({
    async pull(stream) {
      try {
        const next = await reader.read();
        if (next.done) {
          clearTimeout(bodyTimer);
          stream.close();
          return;
        }
        size += next.value.byteLength;
        if (size > LIMIT) {
          failure = 413;
          await reader.cancel();
          stream.error(new Error('Request exceeds body limit.'));
          controller.abort();
          return;
        }
        stream.enqueue(next.value);
      } catch {
        stream.error(new Error('Request body interrupted.'));
        controller.abort();
      }
    },
    cancel() { return reader.cancel(); },
  }) : undefined;
  const headers = new Headers();
  for (const name of ['content-type', 'authorization', 'origin']) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  // Fixed origin and encoded path prevent the proxy becoming an arbitrary URL fetcher.
  const base = process.env.INVARIA_API_URL || 'http://127.0.0.1:8000';
  const target = `${base}/api/${path.map(encodeURIComponent).join('/')}${new URL(request.url).search}`;
  try {
    const upstream = await fetch(target, {
      method: request.method, headers, body, signal: controller.signal,
      redirect: 'manual', cache: 'no-store', duplex: 'half',
    } as RequestInit & { duplex: 'half' });
    const responseHeaders = new Headers();
    for (const name of ['content-type', 'content-disposition', 'cache-control', 'x-content-type-options']) {
      const value = upstream.headers.get(name);
      if (value) responseHeaders.set(name, value);
    }
    return new Response(upstream.body, { status: upstream.status, headers: responseHeaders });
  } catch {
    return Response.json({ detail: failure === 413 ? 'Request exceeds 27 MB limit.' : failure === 408 ? 'Request body timed out.' : 'API request could not complete.' }, { status: failure || 502 });
  } finally {
    clearTimeout(bodyTimer);
    request.signal.removeEventListener('abort', abort);
  }
}

export { proxy as GET, proxy as POST, proxy as PATCH, proxy as DELETE };
