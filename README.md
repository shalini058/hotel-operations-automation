# Hotel Operations Automation System

## Overview

An event-driven Python automation system designed to manage hotel operations through REST APIs, with automated room allocation, housekeeping, guest communication, maintenance and inspection management.

## Key Features

- Automated room allocation based on availability and room category.
- Accessibility and floor restriction detection.
- Guest room upgrade requirement handling.
- Priority-based housekeeping and maintenance scheduling.
- Guest message classification and automated responses.
- Safety incident prioritization and escalation.
- Automatic guest relocation during inspection incidents.
- Room occupancy verification after relocation.
- Event deduplication and pagination.
- API rate limiting and retry mechanisms.
- Automated unit and regression testing.

## Technology Stack

Python, REST APIs, Requests, Pytest, python-dotenv, Git and GitHub.

## Architecture

- `api_client.py` — API communication and authentication.
- `main.py` — Central automation engine.
- `event_processor.py` — Event processing and guest requirements.
- `room_manager.py` — Room allocation and relocation planning.
- `housekeeping.py` — Cleaning operations.
- `guest_support.py` — Message classification and responses.
- `maintenance.py` — Repair scheduling.
- `incident_handler.py` — Inspection management and relocation.

## Installation

Create a virtual environment and install dependencies:

```bash
python -m venv venv
pip install -r requirements.txt
```

Configure environment variables in a `.env` file:

```env
HOTEL_API_URL=your_api_url
HOTEL_API_KEY=your_api_key
```

## Execution

Start an authorized hotel simulation session and run:

```bash
python -u main.py
```

## Testing

```bash
python -m pytest -q
```

## Assessment Results

| Attempt | Score |
|---|---:|
| Practice 1 | 58/100 |
| Practice 2 | 62/100 |
| Practice 3 | 89/100 |
| Practice 4 | 91/100 |
| Final assessment | 34/100 |

## Post-Assessment Improvements

The final assessment exposed limitations in handling unfamiliar natural-language requests and inspection instructions.

A separate improvement branch introduces:

- Expanded accessibility and guest requirement detection.
- Improved inspection deadline and duration parsing.
- Expanded maintenance and safety message classification.
- Improved repair scheduling.
- Room availability prioritization.
- Additional regression tests.

These improvements were developed after the final assessment and have not been validated through another live final run.

## Security

API credentials are managed through environment variables and excluded from version control.

## Future Enhancements

- Semantic natural-language understanding.
- Global room allocation optimization.
- Persistent event state and recovery.
- Improved multilingual support.
- Comprehensive integration and scenario testing.

## Author

Kumari Shalini Dwivedi