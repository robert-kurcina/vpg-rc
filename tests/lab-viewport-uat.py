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
    # A free support marker is centered; a marker sharing a ground stack
    # remains inside its own hex and can be inspected without a ground order.
    page.set_viewport_size({'width': 1180, 'height': 820})
    for directory, occupied in [('frontier-stacks-lab', True), ('kiev-exceptions-lab', False)]:
        page.locator(f'[data-directory="{directory}"]').click()
        expect(page.locator(f'[data-directory="{directory}"]')).to_have_class('game-card active')
        air = page.locator('#board [data-unit-id="air1"][data-support-hex="0,1"]')
        expect(air).to_have_count(1)
        assert air.evaluate("""(el,occupied)=>{
            const svg=el.ownerSVGElement;
            const hex=svg.querySelector('[data-hex-id="0102"] [data-interaction="hex-body"]');
            const hit=el.querySelector('[data-interaction="counter-body"]');
            const transform=hex.getScreenCTM().inverse().multiply(hit.getScreenCTM());
            const points=[[0,0],[50,0],[50,50],[0,50]]
                .map(([x,y])=>new DOMPoint(x,y).matrixTransform(transform));
            if(!points.every(p=>hex.isPointInFill(p)))return false;
            const middle=new DOMPoint(25,25).matrixTransform(transform);
            const b=hex.getBBox();
            return Math.abs(middle.x-(b.x+b.width/2))<.1 &&
                (occupied?middle.y>b.y+b.height/2:Math.abs(middle.y-(b.y+b.height/2))<.1);
        }""", occupied), directory
        before = page.locator('#log').inner_text()
        air.focus()
        page.keyboard.press('Enter')
        expect(page.locator('#selection')).to_contain_text('air1')
        assert page.locator('#log').inner_text() == before
        print('PASS support marker positioning and independent inspection:', directory, flush=True)
    # Reopen the actual stacked scenario and select its visual top counter.
    page.locator('[data-directory="frontier-stacks-lab"]').click()
    expect(page.locator('[data-directory="frontier-stacks-lab"]')).to_have_class('game-card active')
    # Violet opens in replacement, then rail movement, then normal movement.
    expect(page.locator('#phase-status')).to_contain_text('VIOLET · RECONSTITUTE')
    page.locator('#end-phase').click()
    expect(page.locator('#phase-status')).to_contain_text('VIOLET · RAIL-MOVE')
    page.locator('#end-phase').click()
    expect(page.locator('#phase-status')).to_contain_text('VIOLET · MANEUVER')
    ground=page.locator('#board [data-stack-key="4,1"]')
    expect(ground).to_have_count(2)
    top=ground.last.get_attribute('data-unit-id')
    lower=ground.first.get_attribute('data-unit-id')
    before=page.locator('#log').inner_text()
    selected=page.locator(f'#board [data-unit-id="{top}"] [data-interaction="counter-body"]')
    selected.click()
    expect(page.locator('#selection')).to_contain_text('legal destinations')
    assert ground.last.get_attribute('data-unit-id')==top
    expect(page.locator('[data-movement-fill="0502"]')).to_have_count(1)
    selected.click()
    expect(page.locator('#selection')).to_contain_text('Stack order swapped')
    assert ground.last.get_attribute('data-unit-id')==lower
    assert page.locator('#log').inner_text()==before
    print('PASS same-origin click swaps adjacent ground counters without an order', flush=True)
    assert not errors, errors
    browser.close()
