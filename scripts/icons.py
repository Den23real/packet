shapes = {
    'home': '<path d="M3 10 12 3l9 7v11h-6v-8H9v8H3Z"/>',
    'pin': '<path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.7"/>',
    'clock': '<circle cx="12" cy="12" r="9.5"/><path d="M12 6v6l4 2"/>',
    'mail': '<rect x="2" y="4.5" width="20" height="15" rx="3"/><path d="m3 6 9 7 9-7"/>',
    'grid': ''.join(f'<rect x="{x}" y="{y}" width="7" height="7" rx="1.5"/>' for x in (3,14) for y in (3,14)),
    'phone': '<path d="M7.5 2.5c1 0 1.5 1 2.5 5 .3 1-1 2-2 3 1 2.4 3.2 4.7 5.5 5.5l2-2c.7-.7 5.5 1.1 6 2 .5 1 .1 5.5-4 5.5-7 0-15-8-15-15 0-3.5 2.5-4 5-4Z"/>',
    'search': '<circle cx="10.5" cy="10.5" r="7.5"/><path d="m16 16 5 5"/>',
    'cart': '<path d="M2 3h3l3 13h11l3-10H6"/><circle cx="9" cy="20" r="1"/><circle cx="18" cy="20" r="1"/>',
    'truck': '<path d="M4 17H2V5h12v12H8m6-9h4l4 5v4h-2m-6 0h2m-2-4h8"/><circle cx="6" cy="17" r="2"/><circle cx="18" cy="17" r="2"/>',
    'close': '<path d="M5 5l14 14M19 5 5 19"/>',
    'menu': '<path d="M2 5h20M2 12h20M2 19h20"/>',
    'arrow': '<path d="M3 12h17m-7-7 7 7-7 7"/>',
    'up': '<path d="M5 19 19 5M6 5h13v13"/>',
    'file': '<path d="M14 2H6a2 2 0 0 0-2 2v16q0 2 2 2h12q2 0 2-2V8zM14 2v6h6M8 12h8m-8 4h6"/>',
    'plus': '<path d="M4 12h16M12 4v16"/>',
}


def icon(key):
    return f'<svg class="icon" aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">{shapes[key]}</svg>'
