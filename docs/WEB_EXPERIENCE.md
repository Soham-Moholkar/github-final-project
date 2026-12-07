# Web experience

The marketing site explains a scan from source path to human decision. The workspace remains the product interface at `/workspace`; marketing imagery is illustrative and is not a screenshot or security finding.

## Page map

| Route | Purpose |
| --- | --- |
| `/` | Source-path story, sample refund finding, workflow, and audience |
| `/demo` | TaskForge scan walkthrough and source-based review |
| `/product` | Product capabilities and link to the workspace |
| `/invariant` | How INVARIANT assesses source evidence |
| `/customers` | Review scenarios for different teams |
| `/pricing` | Current preview and packaging information |
| `/workspace` | Scan, inspect evidence, review findings, export reports |

## Assets and motion

- `frontend/public/images/optical-bench.webp` is the wide source-path hero. `evidence-detail.webp` is its close-up; `review-team.webp` shows collaborative review. These original images were generated with ChatGPT Images and exported as optimized WebP assets. Replace them in place with the same aspect ratios and update image descriptions whenever their subject changes.
- `frontend/components/site/landing-hero.tsx` measures a desktop-only pinned scroll scene. Its progress drives the photo zoom, close-up reveal, annotation and meter in `frontend/styles/editorial.css`. The animation runs only at a wide, tall viewport when the user has not requested reduced motion.
- `frontend/components/site/chrome.tsx` observes `data-reveal` sections, and `frontend/app/globals.css` defines their entrance. Content is visible without JavaScript and when reduced motion is requested.
- The design uses a bundled Space Grotesk font in `frontend/app/fonts` with its Open Font License. Keep that license when distributing the asset.

The green source path is an art-directed metaphor. The real bundled `BFL001` refund example and its file citation appear as HTML text alongside it. Do not put critical evidence, labels or controls inside generated artwork.

## Editing and checking

Run `npm --prefix frontend run build` after page or style edits. Review `/` at desktop and narrow mobile widths, then check the reduced-motion setting. Make sure the hero headline stays legible, the mobile menu works, image descriptions match the art, and no horizontal overflow appears. Run the API alongside the site to check `/workspace` and its proxy route.
