# Katana demo: supplier confirmation → purchase order

A supplier emails an order confirmation (PDF). Instead of someone typing it into Katana, the
purchasing person drops it into a form:

1. AI (Gemini) reads the PDF, in English or German, into structured data.
2. The flow finds the matching purchase order in Katana and compares every line.
3. **Everything matches** → the delivery date is updated in Katana automatically.
4. **Price or quantity differs** → a review page shows the change; the person approves or rejects.
5. Every decision is written into the purchase order's notes, so the team can see what happened.

Everything is fictional: **Pinewick Furniture OÜ** and its four suppliers don't exist.

## Files

| File | What it is |
|---|---|
| `katana_supplier_confirmation_workflow.json` | The n8n workflow to import |
| `seed_katana.py` | Fills your Katana trial with the demo suppliers, materials and purchase orders |
| `sample-pdfs/` | Four supplier confirmations to upload during the demo |
| `demo_data.py`, `make_pdfs.py` | The data behind the PDFs and the seed script, and the PDF generator |

| PDF | Purchase order | What the flow does |
|---|---|---|
| `01_Lumivald…all_match.pdf` | PO-1001 | Everything matches → updated automatically |
| `02_Kesselbach…DE.pdf` | PO-1002 | German document, everything matches → updated automatically |
| `03_Vilnora…price_change.pdf` | PO-1003 | Fabric price 14.50 → 15.20 → asks for approval |
| `04_Saarepind…short_quantity.pdf` | PO-1004 | Only 45 of 60 delivered now → asks for approval |

## Setup (about 20 minutes)

### 1. Fill Katana with demo data

```bash
cd katana-demo
export KATANA_API_KEY="your-katana-key"       # PowerShell: $env:KATANA_API_KEY="your-katana-key"
python3 seed_katana.py --dry-run              # optional: see what it will create
python3 seed_katana.py
```

Python 3 only, no packages to install. In Katana, open **Buy** and you should see PO-1001 … PO-1004.

### 2. Get a Gemini API key

Create a key at [Google AI Studio](https://aistudio.google.com/apikey). The workflow uses
`gemini-3.1-flash-lite` by default, which has a free tier.

### 3. Start n8n on your laptop

```bash
docker run -it --rm --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n n8nio/n8n
```

Open http://localhost:5678 and create the local owner account. (No Docker? `npx n8n` works too.)

### 4. Import the workflow and add credentials

1. **Workflows → Import from file** → `katana_supplier_confirmation_workflow.json`.
2. Create two credentials of type **Header Auth**:
   - **Katana API**: Name `Authorization`, Value `Bearer your-katana-key` (with the word *Bearer* and a space)
   - **Gemini API**: Name `x-goog-api-key`, Value `your-gemini-key`
3. Select **Gemini API** on *Gemini: extract data*, and **Katana API** on the five *Katana: …* nodes.

### 5. Try it

Click **Test workflow** (or open the form's Test URL from the *Upload confirmation* node), then upload
the PDFs in order 01 → 04. After 03 and 04 you'll get the review page.

To put the demo data back to its starting state:

```bash
python3 seed_katana.py --reset            # all four orders
python3 seed_katana.py --reset PO-1002 PO-1003  # only the ones you list
```

## Settings

At the top of the **Prepare file** node:

- `geminiModel`: e.g. `gemini-3.8-flash` for higher accuracy
- `priceTolerance`: price differences smaller than this (EUR) are ignored

## Good to know

- **Delivery dates.** Katana's API lets you change a row's arrival date only after the row has been
  received. So the flow sets the order's **expected arrival date**, using the latest date the supplier
  confirmed, and Katana applies it to the rows.
- **Rate limit.** Katana allows 60 requests per minute. The flow waits about 1 second between row calls
  and retries automatically on errors.
- **Keys.** They're stored only in n8n's credentials, never in these files. Delete the Katana and Gemini
  keys when you're done with the demo.

## If something goes wrong

| Problem | Fix |
|---|---|
| Gemini returns 400 mentioning `responseJsonSchema` | In *Build Gemini request*, rename `responseJsonSchema` to `responseSchema` |
| Gemini says the model isn't found | Change `geminiModel` in *Prepare file* |
| Katana returns 401 | The credential value must be `Bearer ` + key |
| Katana returns 422 on a row | The row was already received; run `seed_katana.py --reset` |
| "Purchase order not found" | Run `seed_katana.py` first, or check that the PDF's "Your PO" matches |
| The review page has no title or description | Open *Review changes* → Options and set them; field names vary between n8n versions |
| n8n shows a node-version warning | Open the node once and save; older node versions still run |
