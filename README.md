# barnhaus-site-v2

**Staging lane for the Barnhaus Steel Builders site rebuild.** Develops alongside production (BarnhausWebsite repo + barnhaussteelbuilders.com are untouched until cutover).

- Live at **dev.barnhaussteelbuilders.com** (noindexed until cutover)
- Foundation: v13 catalog (18 plans, card grid + PDPs) imported from barnhaus-sell-preview
- Build order: design system → homepage → /plans filters → PDP buy-wiring → gallery → services/contact → calculator plan-matching → cutover checklist
- Parent spec: plans/barnhaus-growth-exit/PHASE1-UNIFICATION.md (Shopify = transaction layer; this site = experience layer)
- All pages noindex on this subdomain — remove the meta ONLY at cutover
