'use client';

import { useEffect, useRef } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import { ArrowDown, ArrowUpRight } from 'lucide-react';

const pinnedMotion = '(min-width: 900px) and (min-height: 700px) and (prefers-reduced-motion: no-preference)';

export function LandingHero() {
  const story = useRef<HTMLElement>(null);
  const stage = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = story.current;
    const frame = stage.current;
    if (!container || !frame) return;

    const motion = window.matchMedia(pinnedMotion);
    let tick = 0;
    let travel = 0;
    let stickyTop = 0;

    function update() {
      tick = 0;
      if (!container || !motion.matches || travel <= 0) return;
      const distance = stickyTop - container.getBoundingClientRect().top;
      const progress = Math.max(0, Math.min(distance / travel, 1));
      const easedProgress = progress * progress * (3 - 2 * progress);
      container.style.setProperty('--trace-progress', String(easedProgress));
    }

    function onScroll() {
      if (motion.matches && !tick) tick = window.requestAnimationFrame(update);
    }

    function measure() {
      if (!container || !frame) return;
      travel = container.offsetHeight - frame.offsetHeight;
      stickyTop = Number.parseFloat(window.getComputedStyle(frame).top) || 0;
      if (motion.matches) update();
      else container.style.removeProperty('--trace-progress');
    }

    measure();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', measure);
    motion.addEventListener('change', measure);
    return () => {
      window.cancelAnimationFrame(tick);
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', measure);
      motion.removeEventListener('change', measure);
    };
  }, []);

  return (
    <section className="trace-story" aria-labelledby="landing-title" ref={story}>
      <div className="trace-stage" ref={stage}>
        <div className="trace-photograph" aria-hidden="true">
          <Image src="/images/optical-bench.webp" alt="" fill sizes="100vw" preload />
        </div>
        <div className="trace-closeup" aria-hidden="true">
          <Image src="/images/evidence-detail.webp" alt="" fill sizes="100vw" />
        </div>
        <div className="trace-shade" aria-hidden="true" />

        <div className="trace-inner">
          <div className="trace-copy">
            <p className="editorial-label">Application security</p>
            <h1 id="landing-title">Trace risk to<br />the source.</h1>
            <p className="trace-deck">
              Scan a repository and follow risky operations back to the code your team can review.
            </p>
            <Link href="/workspace?lens=business" className="button editorial-primary">
              Open workspace <ArrowUpRight size={18} />
            </Link>
          </div>
        </div>

        <a href="#finding-example" className="trace-annotation" aria-label="View the refund amount finding example">
          <span className="trace-reticle" aria-hidden="true" />
          <span className="trace-callout">
            <span className="trace-rule">BFL001 <ArrowUpRight size={13} aria-hidden="true" /></span>
            <span>Refund amount</span>
            <span className="trace-extra" aria-hidden="true">
              <code>routes.ts:4</code>
            </span>
          </span>
        </a>

        <div className="trace-bottom">
          <a href="#finding-example">Follow the evidence <ArrowDown size={15} aria-hidden="true" /></a>
        </div>
        <div className="trace-meter" aria-hidden="true" />
      </div>
    </section>
  );
}
