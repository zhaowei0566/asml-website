# ASML lab website

You only edit the lists in `content/`. The layout, sorting, numbering and
styling are automatic.

## Everyday updates

| To add or change... | Edit this file | What happens automatically |
|---|---|---|
| A news item | `content/news.yml` | Sorted by date, grouped by year, newest 6 shown on the home page |
| A paper | `content/publications.yml` | Paste at the top of its section. Numbered (J29, C51...), grouped by year, formatted as a full citation (volume, issue, year, pages), your name set in bold, DOI linked |
| A group member | `content/people.yml` | Placed under PhD / MS / undergraduate. Add an `end` date and they move to the alumni table |
| An open position | `content/positions.yml` | Set `open: true` or `false`. Open ones are announced on the home page |
| A course or semester | `content/teaching.yml` | |
| Equipment | `content/facilities.yml` | |
| Research projects | `content/research.yml` | |
| Contact details, bio, awards | `content/site.yml` | Updated on every page |

Each file starts with a block you can copy. Two rules keep things working:

1. Keep text inside "double quotes".
2. Keep the indentation the same as the entries around it.

Dates are written year-month, for example `"2027-01"`.
Links inside text are written `[label](https://address)`.

### Photos

Put the image file in `static/img/people/`, `static/img/news/` or
`static/img/research/`, then write its file name in the entry
(`photo: "prince.jpg"`). People without a photo get their initials.
Square photos work best for people.

## Publishing (one-time setup on GitHub)

1. Create a repository (for example under the `ASML-OSU` organization) and upload this folder.
2. In the repository: Settings > Pages > Build and deployment > Source: **GitHub Actions**.
3. From then on, every saved change is published in about a minute.
   You can edit the files directly on github.com (open a file, click the pencil).

If an edit has a formatting mistake, the old site stays online and GitHub
emails you; the Actions tab shows which file and line to fix.

### Using www.osu-asml.com

When you are happy with the new site: Settings > Pages > Custom domain, enter
`www.osu-asml.com`, and at your domain registrar point the `www` CNAME record
to `<organization>.github.io`. Until you do this the Google Site stays live.

## Preview on your own computer (optional)

    pip install -r requirements.txt
    python build.py --serve

Then open http://localhost:8000.

## Changing the design

Colors and fonts are the variables at the top of `static/css/style.css`.
Page layouts are in `templates/`.
