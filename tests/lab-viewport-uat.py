#!/usr/bin/env python3
"""Verify actual mechanics-lab terrain geometry, not historical source maps."""
import argparse
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://127.0.0.1:8766/mechanics-lab.html')
args = parser.parse_args()
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1180, 'height': 820})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(args.url, wait_until='domcontentloaded')
    for directory, count in [('eastern-corridor', 49), ('westbridge-siege', 30)]:
        page.locator(f'[data-directory="{directory}"]').click()
        expect(page.locator('#board [data-interaction="hex-body"]')).to_have_count(count)
        for width, height in [(1180, 820), (390, 844)]:
            page.set_viewport_size({'width': width, 'height': height})
            assert page.evaluate("""()=> {
                const svg=document.getElementById('board'), v=svg.viewBox.baseVal;
                return [...svg.querySelectorAll('[data-interaction="hex-body"]')].every(el=>{
                    const b=el.getBBox();
                    // Hex bodies use local coordinates in translated groups.
                    const matrix=svg.getCTM().inverse().multiply(el.getCTM());
                    const corners=[[b.x,b.y],[b.x+b.width,b.y+b.height]]
                      .map(([x,y])=>new DOMPoint(x,y).matrixTransform(matrix));
                    return corners.every(p=>p.x>=v.x+1&&p.y>=v.y+1&&
                      p.x<=v.x+v.width-1&&p.y<=v.y+v.height-1);
                });
            }"""), (directory, width, height)
        print('PASS complete lab map hex geometry:', directory, flush=True)
    assert not errors, errors
    browser.close()
