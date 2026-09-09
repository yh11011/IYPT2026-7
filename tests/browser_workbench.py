"""Optional end-to-end check: python3 tests/browser_workbench.py (Playwright required)."""
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright


def main():
    root = Path(__file__).resolve().parents[1]
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
            page = browser.new_page(viewport={'width': 1440, 'height': 1000})
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            page.wait_for_url('**/3d-model/')
            page.wait_for_function("Number(document.querySelector('#timeline').max)>10")
            page.locator('#pause').click()

            def download(button):
                with page.expect_download() as info:
                    page.locator('#'+button).click()
                return Path(info.value.path()).read_text()

            original = json.loads(download('exportConfig'))
            page.locator('#moment1').fill('1')
            page.locator('#moment2').fill('1')
            page.locator('#moment3').fill('3')
            page.locator('#applyResearch').click()
            assert '慣量需符合' in page.locator('#parameterStatus').inner_text()
            assert json.loads(download('exportConfig')) == original

            for field, value in [('moment1', '1'), ('moment2', '2'), ('moment3', '2.5'),
                                 ('researchOmega', '10'), ('researchEpsilon', '.01'), ('researchDuration', '3')]:
                page.locator('#'+field).fill(value)
            page.locator('#researchAxis').select_option('1')
            page.locator('#growingMode').click()
            page.locator('#applyResearch').click()
            page.locator('[data-speed="4"]').click()
            page.wait_for_function("document.querySelector('#timeMetric').textContent==='3.000 s'")
            page.wait_for_timeout(120)
            config = json.loads(download('exportConfig'))
            assert config['moments'] == [1, 2, 2.5]
            events = json.loads(download('exportEvents'))
            assert events['full_flip_time'] is not None
            data = download('exportData')
            rows = list(csv.reader(io.StringIO(data)))[1:]
            assert abs(float(rows[-1][0])-3) < 1e-10

            index = len(rows)//3
            page.locator('#timeline').evaluate('(el,i)=>{el.value=i;el.dispatchEvent(new Event("input"));}', index)
            time = float(rows[index][0])
            assert page.locator('#timeMetric').inner_text() == f'{time:.3f} s'
            assert page.locator('#flipMetric').inner_text() == str(sum(t <= time for t in events['reversal_times']))
            readout = [float(x) for x in page.locator('#omegaReadout').inner_text().split(',')]
            assert all(abs(a-float(b)) <= .00051 for a, b in zip(readout, rows[index][1:4]))
            # Scrubbing neither rewrites trajectory nor changes observation end.
            assert download('exportData') == data
            assert json.loads(download('exportEvents')) == events
            page.locator('#stepBack').click()
            assert page.locator('#timeMetric').inner_text() == f'{float(rows[index-1][0]):.3f} s'
            page.locator('#pause').click()
            page.wait_for_function("document.querySelector('#playbackStatus').textContent==='觀察完成'")
            assert download('exportData') == data
            page.locator('#eventList button').last.click()
            assert abs(float(page.locator('#timeMetric').inner_text().split()[0])-events['full_flip_time']) < .01

            # Import arbitrary attitude; display and export must retain q0.
            config.update(q0=[.5, .5, .5, .5], duration=.05)
            page.locator('#importConfig').set_input_files({'name':'config.json','mimeType':'application/json','buffer':json.dumps(config).encode()})
            page.wait_for_function("document.querySelector('#timeMetric').textContent==='0.050 s'")
            assert json.loads(download('exportConfig'))['q0'] == config['q0']
            page.locator('#clearConfig').click()
            assert page.locator('#omega').is_enabled()

            page.set_viewport_size({'width':390,'height':844})
            page.locator('#menu').click()
            assert page.locator('#researchForm').is_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            assert page.locator('#timeline').bounding_box()['width'] > 30
            assert not errors, errors
            browser.close()
        print('Workbench browser checks: PASS (edit, validation, events, replay, export, import, mobile)')
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
