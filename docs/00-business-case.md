# 00 Business case

Project name: Groundwork. Tagline: verified product copy for appliance parts catalogs.

## The problem

Sellers of appliance parts and accessories (filters, heating elements, brackets, gaskets, seals) list hundreds to thousands of SKUs. Supplier data arrives as spreadsheets with terse titles, two to five feature bullets and specs scattered across columns. Someone must turn every row into a listing that is accurate and consistent.

Today there are two options, and both fail in a different way.

1. Write by hand. Accurate but slow and inconsistent across writers.
2. Paste into a general chatbot. Fast, but general models reformat and invent specs. In your own benchmark the base Qwen3-4B converted 12-7/8 to 12.38, added Markdown, and produced fully grounded numbers on only 88.0 percent of the 50 held-out products.

A wrong dimension, voltage or part code on a parts listing causes wrong-part purchases, returns and bad reviews. The cost of a wrong number is far higher than the cost of a plain sentence. That asymmetry is the product.

Treat the cost claims above as hypotheses until the validation plan below confirms them with real sellers.

## The product in one sentence

Groundwork writes catalog copy that says only what the supplier data supports, proves it number by number, and blocks anything it cannot prove.

## Why a small fine-tuned model is the right tool

- Behavior: trained on 3,155 curated examples where every number is grounded in the input. Output is clean single-paragraph catalog copy, no Markdown.
- Evidence on all 316 held-out products: mean number grounding 0.9951, 308 of 316 (97.5 percent) with every number grounded, mean word grounding 0.9486.
- Cost and privacy: a 4B model runs on a free GPU quota, on a laptop through GGUF, or on-premises. Supplier price lists and unreleased SKUs do not have to go to a third-party API.
- Honest positioning: the 4-gram copy ratio is 0.607, so it is a faithful rewriter of supplied facts, not a creative copywriter. That is exactly what a parts catalog needs.

## Users

Primary: catalog manager at a small marketplace seller or parts distributor with 500 to 20,000 SKUs.
Secondary: freelance listing writers and small agencies; store owners migrating a catalog to Shopify or WooCommerce.

Job to be done: when I receive a new supplier sheet, I want reviewable listings today so I can publish this week without wrong specs.

## Value metrics

| Metric | Definition | Target | How to measure |
|---|---|---|---|
| Time to first verified listing | New visitor, sample catalog, until one item is approved | under 2 minutes | Stopwatch test with 3 people, plus an in-app timer event |
| Verified rate | Share of items with verdict verified at first pass | measure on all 316 test products, target at least 85 percent | `eval.run --full` with the verification engine |
| Blocked precision | Of items blocked, share that truly contain an unsupported number | at least 90 percent | Manual audit of 50 blocked items |
| Edit rate | Median normalized edit distance between generated and approved text | under 0.15 | reviews.edit_ratio |
| Review time vs manual time | Minutes per listing reviewing vs writing from scratch | at least 3 times faster | Timed test with 3 to 5 people on 10 SKUs each |

## ROI model (illustrative, replace with measured values)

Manual cost = SKUs x manual minutes x hourly rate / 60.
Groundwork cost = SKUs x review minutes x hourly rate / 60.

Example with made-up inputs: 2,000 SKUs, 8 manual minutes, 1.5 review minutes. Manual effort is 267 hours, review effort is 50 hours, saving 217 hours. The in-app calculator lets the visitor change all three inputs and labels the result as an estimate.

## Validation plan (the part most portfolios skip)

1. Talk to 5 sellers. Sources: Amazon, eBay, Daraz and Shopify seller communities, local appliance spare parts shops in Islamabad and Rawalpindi, freelance listing writers. Ask how they write listings today, what a wrong spec costs them, and how many SKUs they list per month.
2. Run a 30-minute test per person: give 10 real or realistic SKUs, time manual writing, then time review in Groundwork. Record edits and any blocked items they disagree with.
3. Put the results in the README as a small table with n and caveats. Three honest data points beat a made-up statistic.
4. Write one page of quotes and lessons in docs/case-study.md.

## Positioning

Do: appliance parts and accessories, English, grounded copy, proof for every number, human approval before export.
Do not: general marketing copy, SEO keyword stuffing, auto-publishing to marketplaces, other product categories, compatibility claims that are not in the source data.

## Risks and honest limits

| Risk | Mitigation |
|---|---|
| Model trained on Amazon Appliances only | Readiness check warns on non-appliance input; positioned as appliance parts |
| 8 of 316 test outputs had ungrounded numbers | Verification engine blocks them; failure analysis page shows each case |
| 50-product benchmark looks much better than the full test (ROUGE-L 0.77 vs 0.47) | Headline the 316-product numbers everywhere |
| Quantization or merging may change quality | Serving fidelity study before launch (docs/02) |
| Free GPU quota is small | Cache, batch, precomputed sample catalog, local GGUF mode, visible quota meter |
| Free-tier services change terms | Re-check limits before launch; provider-agnostic LLM client |

## After the MVP

Compatibility and fitment extraction with the same verify-everything approach, more appliance categories with a second fine-tune, Shopify app, active learning from approved edits (the JSONL export is the seed), Urdu and Arabic listings.
