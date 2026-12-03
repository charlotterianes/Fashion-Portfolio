# 👗 Wardrobe Portfolio Tracker

Treat your closet like an investment portfolio. Each item is an asset, each outfit photo is a trade log.

**What it calculates**
- Cost-per-wear, depreciation, P&L (resale value minus purchase price), annualised return
- Portfolio allocation by category, with over-concentration warnings and an HHI score
- "Dead weight" list: expensive items you barely wear
- A photo gallery where each outfit links to the items in it

![Screenshot](docs/screenshot.png)

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Use your own data

1. Edit `data/items.csv`: one row per item (`resale_value` is what you could sell it for today).
2. Put your pictures in `images/`.
3. Edit `data/outfits.csv`: one row per photo. `item_ids` is a `;`-separated list of `item_id`s from items.csv.

Wears are counted as the `wears` column plus the number of outfit photos featuring the item.

## Project layout

```
app.py              Streamlit UI
wardrobe/metrics.py Pure-pandas finance logic (easy to test)
data/               items.csv, outfits.csv
images/             your outfit photos
```
