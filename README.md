# Market Data Downloader

An unofficial Python utility for downloading historical OHLC candles from the
Deriv public WebSocket API and saving them as CSV files. This project is
independent of Deriv and is not endorsed by or affiliated with Deriv.

## Requirements

Python 3.11 or newer and an internet connection.

## Installation

Clone or download this repository, then run the following commands from its
root directory.

```sh
python -m venv .venv
```

Activate the environment using `.venv\Scripts\Activate.ps1` on Windows
PowerShell or `source .venv/bin/activate` on macOS or Linux. Then install
the dependencies.

```sh
pip install -r requirements.txt
```

## Usage

Edit `SYMBOL`, `START`, and `END` in `main.py`, then run

```sh
python main.py
```

The example requests gold (`frxXAUUSD`) from December 14 through December 18,
2026. Dates are UTC. The end boundary is exclusive for candle opens, and only
candles that close at or before `END` are included. The example sets `END`
to December 19 at 00:00 UTC. Available history depends on the API and market
schedule. Use the API's [active symbols](https://developers.deriv.com/docs/data/active-symbols/)
endpoint to find the exact symbol spelling.

By default, the program writes `data/<symbol>/1h.csv` and
`data/<symbol>/1m.csv`. Each file contains `datetime` (UTC candle open),
`Open`, `High`, `Low`, and `Close`. **Running again overwrites the
existing files for the same symbol and timeframe**, even if the dates differ.
The `data/` directory is ignored by Git.

For use from Python:

```python
from datetime import UTC, datetime
from data_downloader import download_asset_sync

start = int(datetime(2026, 12, 14, tzinfo=UTC).timestamp())
end = int(datetime(2026, 12, 19, tzinfo=UTC).timestamp())
download_asset_sync("frxXAUUSD", start, end, {"1m": 60})
```

In an existing asynchronous application, await `download_asset` instead of
calling the synchronous wrapper.

## Tests

Run the offline tests from the repository root.

```sh
python -m unittest discover -s tests -v
```

## API and limitations

The downloader uses the public [ticks history API](https://developers.deriv.com/docs/data/ticks-history/)
without an account token. It requests historical candles in batches and stops
if pagination makes no progress. API limits, market closures, and available
history can affect the returned data. Receive operations time out after
30 seconds. API errors are reported to the caller.

Check Deriv's [terms of use](https://deriv.com/terms-and-conditions/general-terms-of-use)
before redistributing market data. Deriv is a registered trademark of its
owner. No market data is included in this repository.

## License

The source code is available under the [MIT License](LICENSE).
