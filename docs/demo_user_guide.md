# Demo user guide

## Run on Windows

Open PowerShell in the project root and run:

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlit prints a local address in the terminal. Open that address in a browser. Stop the local server with **Ctrl+C**.

If setting up a fresh Python 3.10 virtual environment, install the small demo dependency set from the project root:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-demo.txt
```

The project `.venv` already contains these dependencies. The app uses local files only; it needs no database, API key, account, or network data service.

## Use the form

1. Choose a region and optionally a province/city.
2. Select one or more catalog categories that interest you.
3. Optionally enter a maximum budget. The default mode excludes only higher source-checked listed prices and clearly marks unknown prices. Enable strict mode to keep only items with a source-checked VND amount at or below the entered maximum.
4. Optionally enter trip duration. Catalog v4 currently has no duration values, so the app will report that duration fit cannot be confirmed and will not filter items by guessed duration.
5. Select **Người dùng mới** to rank from the preferences you entered, or select a **Synthetic user ID** to use that simulated user's train history. These IDs are synthetic examples, not accounts.
6. In advanced options, Protocol B hides any item the selected synthetic user has previously viewed or positively interacted with. Protocol A hides only items with a prior like/save/visit. For a new user, both protocols have the same candidate set.
7. Choose a result count and optional name/price sort, then select **Tìm gợi ý**. Price sorting uses only source-checked amounts; other prices sort after them and do not affect the order by their unverified amount.

The score indicates relative ordering for this request. It is not a probability or a promise of preference. Each result explains category/location matches, history signal or popularity fallback. Missing catalog fields are shown as unavailable.

## Empty results

Clear one or more filters, turn off strict budget mode, or switch to all-country search. The app reports an empty state instead of inventing substitute items.
