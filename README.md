# Underfoot: an AI contract review product

A demonstration project by Northstar Data Analytics. Underfoot reads a contract, finds the clauses that could cost you and explains them in plain words. The company, its customers and the sample contracts are made up. The AI, the app and the test results are real.

## See it on your computer

You need Node 22 or newer.

```bash
npm install
```

```bash
npm run dev
```

Then open http://localhost:8794. Choose Ottilie (owner), Kwame (reviewer) or Ren (reader). The sign-in code shows on screen.

## Put it online (Cloudflare)

1. Create the database with `npx wrangler d1 create contract-review-demo`, and put the id it prints into `wrangler.jsonc`.
2. Run `npm run deploy`.

Each visitor gets a private copy of the demo, deleted after 24 hours. The site asks search engines not to list it (`X-Robots-Tag` in `public/_headers`).

## How it works

- **Finding clauses.** A small language model (`public/ai/model.onnx`, about 23 MB) reads each sentence in the visitor's browser. It knows 25 kinds of clause.
- **Weighing them.** `public/rules.js` compares what the clause says with the team's own limits. No AI is involved in this step, so the same clause always gets the same answer.
- **Where contracts go.** On the home page, nowhere: they stay on the device. In the app, the text and the results are saved for the team.

## Turn on payments

The public demo leaves this off, and changes plans without a card. The code follows Stripe's documented format and is tested with signed stand-in messages. It has not been run against Stripe itself, so try it in Stripe's test mode first.

1. Create a price in Stripe for Team and for Firm.
2. Set `PRICE_TEAM` and `PRICE_FIRM` in `wrangler.jsonc`.
3. Add `STRIPE_KEY` and `STRIPE_WEBHOOK_SECRET` with `npx wrangler secret put`.
4. Point a Stripe webhook at `/api/stripe`, for `checkout.session.completed`, `customer.subscription.updated` and `customer.subscription.deleted`.
5. Turn on Stripe’s customer portal and let customers switch between the two prices or cancel. If someone already pays, Underfoot sends them there to change plan.

## Before real customers use it

- Set `DEMO` to `off` and connect an email service where `src/worker.js` says so.
- Test the model on contracts like yours. It learned from American business contracts.
- Have the security, the privacy policy and the wording checked by someone qualified. Underfoot isn't legal advice.

## Tests

| Command | What it checks |
|---|---|
| `npm test` | The rules, dates and splitting into sentences |
| `npm run test:api` | Sign-in, roles, keeping teams apart, limits, invitations, sharing, payment messages, deletion |
| `npm run test:browser` | Full journeys on computer and phone, accessibility. Needs Playwright, and the site running |

## The accuracy test

`public/results.json` holds the results on CUAD's 102 test contracts. To repeat it, get CUAD v1 and follow the order at the top of `scripts/evaluate.mjs`. `scripts/prepare.mjs`, `scripts/train.py` and `scripts/export.py` are the training steps. `model/frozen.json` records the exact files that were tested. If you change one of them, the test refuses to run.

## Who made what

- Contracts for training and testing: CUAD v1 by The Atticus Project (CC BY 4.0). We split them into sentences. Some short passages appear on the accuracy page.
- Starting model: all-MiniLM-L6-v2 by sentence-transformers (Apache 2.0). We trained it further.
- Reading in the browser: ONNX Runtime Web (MIT). PDFs: PDF.js (Apache 2.0).
- Typefaces: Young Serif, Literata, Schibsted Grotesk (SIL Open Font Licence).
- The walk on the front page: three.js (MIT), our own scene in `walk/`. `npm run build:walk` bundles it, and `node walk/pictures.cjs` retakes the still pictures shown without 3D
- The earlier 3D pictures (`pictures-3d/`), sample contracts and icons were made for this project.

## Hosting on Vercel

Import the repository and deploy. `vercel.json` holds everything Vercel needs: nothing is installed or built, the `public` folder is served as it is, and page addresses and headers match the Cloudflare set-up.

Vercel only serves files here, so the server code in `src/` runs inside the visitor's browser instead (`public/local/`, made by `npm run build:vercel`). It is the same code on the same SQL, with the database kept in that browser. Limits to know about:

- Everything stays in one browser. Invitations and shared links open only in the browser that made them, and card payments are off.
- Its rules can be bypassed by someone editing their own copy, which is fine for a demonstration and not for real use. For real use, deploy the server version.
- Run `npm run build:vercel` again after changing `src/`, `migrations/` or the shared rules, and commit the result.
