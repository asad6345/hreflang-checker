# Hreflang Checker

![tests](https://github.com/asad6345/hreflang-checker/actions/workflows/tests.yml/badge.svg)

Check hreflang tags on international websites, including return links between pages.

## What it does

- Invalid language and region codes, with hints for common mistakes such as `en-UK`
- Missing self-references and missing return links
- Alternates that redirect or return an error
- Relative URLs and one code pointing to several URLs
- Conflicts with canonical and noindex

## Install

Requires Python 3.9 or later. Automatic tests run on 3.13 and 3.14.

```bash
git clone https://github.com/asad6345/hreflang-checker.git
cd hreflang-checker
pip install -r requirements.txt
```

## Usage

```bash
python hreflang_checker.py https://example.com/en/ https://example.com/de/
python hreflang_checker.py --file urls.txt --output issues.csv
```

## Good to know

- Reads hreflang from the HTML only, not from XML sitemaps or HTTP headers.
- Each alternate page is fetched once, with a delay between requests (`--delay`).
- A missing `x-default` is shown as a note because it is optional.
- The exit code is 1 when issues are found.

## Tests

```bash
pip install pytest
pytest
```

## Related tools

- [Log File Analyzer](https://github.com/asad6345/log-file-analyzer)
- [Schema Validator](https://github.com/asad6345/schema-validator)
- [Internal Link Graph](https://github.com/asad6345/internal-link-graph)
- [Redirect Mapper](https://github.com/asad6345/redirect-mapper)
- [GSC Insights](https://github.com/asad6345/gsc-insights)
- [Technical SEO Audit Tool](https://github.com/asad6345/technical-seo-audit-tool)

## Author

Designed by **Asad Sharif**, technical SEO specialist.
