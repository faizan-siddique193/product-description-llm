# Free tier rule

Everything in the default path must run at zero cost and without a payment method where possible.

Allowed in the default path: Vercel Hobby, Neon Free, Hugging Face (Hub, ZeroGPU Gradio Space), GitHub and GitHub Actions on a public repo, Auth.js with GitHub or Google OAuth, Sentry free plan, Google Fonts through next/font, local Docker with llama.cpp.

Not allowed in the default path: any paid API (OpenAI, Anthropic, Together, Replicate and similar), paid GPU hosts, paid Redis or queues, paid monitoring, paid email.

Rules:
- If a feature seems to need a paid service, stop and propose a free alternative in the plan.
- The inference Space has a small daily GPU quota. Cache by input hash, batch up to 8 products per call, and record every call in quota_ledger.
- When quota is exhausted the app must degrade gracefully: serve cached results, show the sample catalog, show the quota meter at zero, and never show a raw error.
- Never add a polling loop faster than 2 seconds.
- Database storage is 1 GB. Guest data expires after 7 days. Do not store raw uploaded files in Postgres; keep normalized rows only.
