#!/bin/bash
set -eu
echo '<?xml version="1.0" encoding="UTF-8"?>'
echo '<components version="0.16" origin="aphenaris">'
sed '1d; s@<id>local.aphenaris.Voyager</id>@<id>local.aphenaris.Voyager.desktop</id>@; /<id>/a\  <pkgname>aphenaris-voyager</pkgname>\n  <icon type="stock">local.aphenaris.Voyager</icon>' local.aphenaris.Voyager.metainfo.xml
echo '</components>'
