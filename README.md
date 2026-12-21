# GitLang — GitHub Language Analyzer

GitLang is a Python-based command-line tool that analyzes programming
language usage across public GitHub repositories using the GitHub REST API.

It collects GitHub users, retrieves their repositories, and calculates
language distribution based on the total number of bytes written in
each programming language.

## Features

- GitHub REST API integration
- User and repository collection
- Repository pagination and local caching
- API rate limit and network error handling
- Atomic repository cache updates
- Configurable analysis through CLI arguments
- JSON and CSV statistics export
- Bar and pie chart visualization

## Technologies

- Python
- Requests
- Matplotlib
- Python-dotenv
- GitHub REST API
- Argparse

## Installation

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a `.env` file in the project directory:

```env
GITHUB_TOKEN=your_github_token
```

## Usage

Run with default settings:

```bash
python main.py
```

Analyze up to 100 users and 20 repositories per user:

```bash
python main.py --users 100 --repos 20
```

Display available arguments:

```bash
python main.py --help
```

## Output

| File              | Description                        |
| ----------------- | ---------------------------------- |
| statistics.json   | Language statistics in JSON format |
| statistics.csv    | Language statistics in CSV format  |
| languages_bar.png | Top 15 programming languages       |
| languages_pie.png | Language distribution chart        |

## Visualization

### Programming Language Ranking

![Language Ranking](languages_bar.png)

### Programming Language Distribution

![Language Distribution](languages_pie.png)

## Limitations

Results are based on the analyzed repositories and do not represent
the entire GitHub platform.

Language percentages are calculated by total code bytes, not by the
number of users or repositories.

Large-scale analysis is subject to GitHub API rate limits.

## Version

v1.0.0
