# Hotel Operations Automation System

## Overview

An event-driven Python automation engine for managing hotel operations through REST APIs.

## Features

- Automated room allocation and room category validation.
- Wheelchair accessibility and maximum floor restrictions.
- Guest room upgrade requirement detection.
- Priority-based housekeeping and maintenance scheduling.
- Guest message classification and automated responses.
- Safety-related message prioritization.
- Inspection notice detection and restricted room management.
- Guest relocation planning and destination conflict prevention.
- Duplicate event protection.
- API rate limiting and exponential backoff.
- Graceful shutdown and execution summaries.

## Technology Stack

Python, REST APIs, Requests, Pytest, python-dotenv, Git and GitHub.

## Installation

```bash
python -m venv venv
```

Activate the virtual environment and install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file with the following configuration:

```env
HOTEL_API_URL=your_api_url
HOTEL_API_KEY=your_api_key
```

## Execution

Start an active hotel simulation session and execute:

```bash
python -u main.py
```

## Automated Testing

```bash
python -m pytest -q
```

Latest verified result: 47 passed.

## Practice Performance

| Metric | First Practice | Second Practice |
|---|---:|---:|
| Overall score | 58/100 | 62/100 |
| Events processed | 52 | 52 |
| Guest messages replied | 10 | 11 |
| Repairs dispatched | 3 | 3 |

## Security

API credentials are stored in environment variables and excluded from version control.

## Current Limitations

Guest relocation planning is implemented. Automatic relocation execution requires live API verification. Guest message classification uses rule-based keyword detection.

## Author

Kumari Shalini Dwivedi