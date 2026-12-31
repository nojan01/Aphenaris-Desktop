"""Generate Shell and GTK styles from a single Aphenaris palette."""
def generate(out):
    shell=[]
    gtk=[]
    for mode,surface,card,ink,muted,edge,start,end,hover,focus,active in (
        ('night','#10172c','#1b2540','#edf6ff','#b9cae6','#435779','#102c41','#28204a','#314568','#78efff','#364a85'),
        ('day','#f0f5ff','#ffffff','#142440','#425779','#94abce','#daf5ff','#ede7ff','#d9e8ff','#006982','#c5dcff')):
        def rule(selectors,style,app=False):
            prefix=('window.vel-'+mode if app else '#uiGroup.vel-'+mode)
            names=', '.join(prefix+(' '+n.strip() if n.strip() else '') for n in selectors.split(','))
            (gtk if app else shell).append(names+' { '+style+' }')
        border=f'border: 1px solid {edge};'
        rule('.popup-menu-content, .quick-settings, .modal-dialog, .notification-banner, .vel-results',
             f'background-color: {surface}; color: {ink}; {border} border-radius: 18px;')
        rule('.popup-menu-item, .vel-hit',f'color: {ink}; border-radius: 11px;')
        rule('.popup-menu-item:hover, .popup-menu-item:focus, .vel-hit:hover, .vel-selected',
             f'background-color: {hover}; color: {ink};')
        rule('.vel-spaces-toggle:checked, .vel-spaces-toggle:open',f'background-color: {active}; color: {ink};')
        rule('.vel-space .popup-menu-icon',f'color: {focus};')
        rule('.vel-space',f'background-color: {card}; color: {focus}; font-weight: bold; border-radius: 11px;')
        rule('.vel-space:hover, .vel-space:focus',f'background-color: {active}; color: {ink};')
        rule('.popup-menu-item:insensitive',f'color: {muted};')
        rule('.quick-toggle, .modal-dialog .modal-dialog-button',f'background-color: {card}; color: {ink}; border-radius: 12px;')
        rule('.quick-toggle:hover, .modal-dialog .modal-dialog-button:hover',f'background-color: {hover};')
        rule('.quick-toggle:checked, .modal-dialog .modal-dialog-button:default',f'background-color: {active}; color: {ink};')
        rule('.modal-dialog .destructive-action', 'background-color: #a92044; color: white;')
        rule('.popup-menu-item:focus, .quick-toggle:focus, .modal-dialog-button:focus',f'box-shadow: inset 0 0 0 2px {focus};')
        rule('.vel-orbit',f'background-color: {surface}; color: {ink}; border-color: {edge}; caret-color: {focus}; selection-background-color: {active};')
        rule('.vel-orbit:hover, .vel-orbit:focus',f'border-color: {focus}; background-color: {card};')
        rule('.vel-orbit StIcon, .vel-orbit .hint-text',f'color: {muted};')
        rule('.vel-orbit, .vel-hit','font-size: 1em;')
        rule('#dashtodockContainer.bottom #dash .dash-background',
             f'background-color: {surface}; background-gradient-direction: horizontal; background-gradient-start: {start}; background-gradient-end: {end}; border-color: {edge};')
        rule('#dashtodockContainer.bottom #dash .app-grid-running-dot',f'background-color: {focus};')
        rule('#dashtodockContainer.bottom #dash .overview-tile:hover .overview-icon', f'background-color: {hover};')
        rule('#panel.vel-panel',f'color: {ink}; border-bottom: 1px solid {edge};')
        rule('#panel.vel-panel .panel-button',f'color: {ink}; border-radius: 12px;')
        rule('#panel.vel-panel .panel-button:hover, #panel.vel-panel .panel-button:active',f'background-color: {hover}; color: {ink};')
        rule('#panel.vel-panel .vel-meter-key',f'color: {focus}; font-weight: bold;')
        rule('#panel.vel-panel .clock',f'background-color: {card}; color: {ink}; border-radius: 14px; padding: 2px 14px;')
        def app(sel,style):rule(sel,style,True)
        app('',f'background-color: {surface}; color: {ink};')
        app('headerbar',f'background-image: linear-gradient(110deg,{start},{end}); color: {ink}; box-shadow: inset 0 -1px {edge};')
        app('headerbar windowcontrols button > image',f'background-color: {card}; color: {ink}; border-radius: 8px;')
        app('headerbar windowcontrols button:hover > image',f'background-color: {hover};')
        app('headerbar windowcontrols button.close:hover > image','background-color: #ae2044; color: white;')
        app('list.boxed-list, popover > contents',f'background-color: {card}; color: {ink}; border-radius: 16px;')
        app('list.boxed-list > row:focus-visible, button:focus-visible',f'outline: 2px solid {focus}; outline-offset: -3px;')
        app('entry:focus-within, searchentry:focus-within, switch:focus-visible',f'outline: 2px solid {focus}; outline-offset: 1px;')
        app('button.flat:hover',f'background-color: {hover}; color: {ink};')
        app('.vel-preview-bar',f'background-image: linear-gradient(110deg,{start},{end}); {border} border-radius: 21px;')
        app('.vel-preview-search',f'background-color: {card}; color: {muted}; {border} border-radius: 24px; padding: 6px 24px;')
    shell.append('.vel-brand { spacing: 9px; } .vel-app-name { font-weight: bold; max-width: 16em; }')
    gtk.append(""".vel-preview {
        background-image: radial-gradient(ellipse at 70% 120%, #725fc6, transparent 70%),
                          linear-gradient(135deg,#0d1934,#19495c 55%,#191835);
        border-radius: 18px; padding: 18px;
    }
    .vel-preview-bar {background-color: #243357; border-radius: 21px;}
    .vel-preview-search {background-color: #162138; color: #daedff; border-radius: 24px; padding: 6px 24px;}
    """)
    with (out/'stylesheet.css').open('a') as f:f.write('\n'+'\n'.join(shell))
    (out/'aphenaris.css').write_text('\n'.join(gtk))
