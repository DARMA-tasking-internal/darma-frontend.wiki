#!/usr/bin/env python3

from sys import argv, exit, version_info
from os.path import exists
import re

if version_info.major < 3:
    raise SystemExit("This script uses Python 3")

url_template = 'https://github.com/DARMA-tasking/darma-frontend/blob/{branch}/src/include/{path}'
branch = '0.5-devel'

if len(argv) != 2:
    print("Usage: auto_link.py FILENAME")
    exit()
filename = argv[1]
if not exists(filename):
    raise IOError("No such file '{}'".format(filename))

with open(filename, 'r') as f:
    old_contents = f.read()

file_pattern = r'(?<!\[)[\*`]?((?:darma|tinympl)/\S+\.(?:hpp|h))[\*`]?(?!\s*[\]\)])'

found = False
for m in re.finditer(file_pattern, old_contents):
    found = True
    print("Filename string would be replaced with link:\n    {}\n  would be"
          " replaced with:\n    [{}]({})".format(
              m.group(0), m.group(0), url_template.format(
                branch=branch, path=m.group(1)
              )
          ))
if not found:
    print("No filenames found to link in file {}".format(filename))
    exit()

response = input('Make these replacements? [Yn] ')
if response not in ['n', 'no']:
    with open(filename, 'w+') as f:
        print(
            re.sub(
                file_pattern,
                r'[\1]({})'.format(
                    url_template.format(branch=branch, path=r'\1'),
                ),
                old_contents
            ),
            file=f
        )


