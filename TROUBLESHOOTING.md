# Troubleshooting

This guide covers common problems when reading or contributing to the Ultimate AI Engineering Guide.

The live site is https://mchittineni.github.io/ultimate-ai-engineering-guide/ . It has no backend and no build step, so if a page does not load, check that link first.

## A question link does not open

- Start from the topic index linked in [README.md](README.md) and open the question from there.
- Check that the file name matches the slugified question title, as described in [CONTRIBUTING.md](CONTRIBUTING.md).
- Search the repository for part of the title in case the question moved to another topic.

## The knowledge graph does not load

- Reload the page and try a current browser with JavaScript enabled. The graph is a 2D SVG view, so it needs no special graphics support.
- Check the browser console for the first error and include it if you open an issue.

## Content validation fails

- Run `python3 scripts/validate_content.py` and read the first error it reports.
- Confirm that the question follows the four-part structure in [README.md](README.md): short answer, detail, example and interview tips.
- Do not edit generated indexes by hand. Regenerate them with the scripts described in [CONTRIBUTING.md](CONTRIBUTING.md).

## Still stuck

Open an issue with the page or file you were using, the command you ran if any, and the full error message.
