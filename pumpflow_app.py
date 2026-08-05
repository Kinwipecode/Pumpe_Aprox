"""Portable PumpFlow launcher.

The HTML application remains the source of truth. This launcher only starts the
local API and opens the existing web UI, so it can later be packaged as an EXE.
"""

import threading
import time
import webbrowser

import server


def main():
    server_thread = threading.Thread(target=server.run_server, daemon=True)
    server_thread.start()
    time.sleep(0.5)
    url = f"http://127.0.0.1:{server.RUNTIME_CONFIG['port']}/index.html"
    webbrowser.open(url)
    print(f"PumpFlow geöffnet: {url}")
    try:
        while server_thread.is_alive():
            time.sleep(1)
    except KeyboardInterrupt:
        print('PumpFlow wird beendet.')


if __name__ == '__main__':
    main()
