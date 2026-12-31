from width import titles,width,Path
font=Path('/boot/grub/fonts/unicode.pf2')
cfg="""menuentry 'Debian GNU/Linux' {
}
submenu 'Advanced options for Debian GNU/Linux' {
    menuentry 'Long nested kernel name that should not affect the top level' {
    }
}
    menuentry 'UEFI Firmware Settings' {
    }
"""
assert len(list(titles(cfg)))==3
assert width(cfg,font)==380
for name in ['Ein weiteres Betriebssystem auf einer zweiten Festplatte','Windows Boot Manager','Erweiterte Optionen für Debian GNU/Linux']:
    w=width(cfg+'menuentry "'+name+'" {\n}\n',font)
    assert w==max(380,len(name)*8+84)
    print(name,w)
assert width(cfg,font)==380
