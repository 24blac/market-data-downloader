import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pandas as pd

import data_downloader as downloader


def candle(epoch):
    return {"epoch": epoch, "open": 1, "high": 2, "low": 1, "close": 2}


class FakeConnection:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


class DownloaderTests(unittest.IsolatedAsyncioTestCase):
    async def test_fetch_chunk_reports_api_error(self):
        ws = AsyncMock()
        ws.recv.return_value = json.dumps({"error": {"message": "bad symbol"}})
        with self.assertRaisesRegex(RuntimeError, "bad symbol"):
            await downloader.fetch_chunk(ws, "R_100", 60, 10, 120)
        request = json.loads(ws.send.call_args.args[0])
        self.assertEqual(request["end"], "120")

    async def test_pagination_stops_on_repeated_chunk_and_filters(self):
        chunks = [[candle(120), candle(180), candle(240)], [candle(120)]]
        with tempfile.TemporaryDirectory() as directory:
            with (
                patch.object(downloader, "OUTPUT_DIR", Path(directory)),
                patch.object(downloader.websockets, "connect", return_value=FakeConnection()),
                patch.object(downloader, "fetch_chunk", new=AsyncMock(side_effect=chunks)) as fetch,
                patch.object(downloader.asyncio, "sleep", new=AsyncMock()),
            ):
                path = await downloader.download_candles("R_100", "1m", 60, 100, 240)
            frame = pd.read_csv(path)
            self.assertEqual(len(frame), 2)
            self.assertEqual(list(frame.columns), ["datetime", "Open", "High", "Low", "Close"])
            self.assertEqual(fetch.await_args_list[1].args[-1], 119)

    async def test_invalid_range(self):
        with self.assertRaises(ValueError):
            await downloader.download_asset("R_100", 200, 100)

    async def test_symbol_with_underscore_is_accepted(self):
        with patch.object(downloader, "download_candles", new=AsyncMock(return_value=Path("test.csv"))):
            paths = await downloader.download_asset("R_100", 0, 120, {"1m": 60})
        self.assertEqual(paths, [Path("test.csv")])


if __name__ == "__main__":
    unittest.main()
