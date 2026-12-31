from pathlib import Path
from gi.repository import Gio
from vel_text import language
def show():
    base=Path(__file__).resolve().parent
    target=base/f'help-{language}.html'
    Gio.AppInfo.launch_default_for_uri((target if target.is_file() else base/'help-en.html').as_uri(),None)
if __name__=='__main__':
    show()
