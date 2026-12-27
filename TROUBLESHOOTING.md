# Troubleshooting

This guide covers common problems when reading or contributing to the Ultimate AI Engineering Guide.

## A question link does not open

- Start from the topic index linked in README.md and open the question from there.
- Check that the file name matches the slugified question title, as described in CONTRIBUTING.md.
- Search the repository for part of the title in case the question moved to another topic.

## Content validation fails

- Run python3 scripts/validate_content.py and read the first error it reports.
- Confirm that the question follows the four-part structure in README.md: short answer, detail, example and interview tips.
- Do not edit generated indexes by hand. Regenerate them with the scripts described in CONTRIBUTING.md.

## The knowledge graph does not load

- Try the graph in a current desktop browser with WebGL enabled.
- Reload the page and check the browser console for failed requests.
- If the graph still fails, use the topic indexes in README.md to reach the same questions.

## Still stuck

Open an issue with the page or file you were using, the command you ran if any, and the full error message.
