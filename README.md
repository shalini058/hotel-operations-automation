# Hotel Operations Automation System

## Overview

A Python-based automation engine designed to manage hotel operations through REST APIs in a simulated hotel environment.

## Features

- Automated room allocation based on availability and guest requirements.
- Accessibility and room upgrade requirement detection.
- Guest arrival prioritization.
- Automated housekeeping and maintenance dispatch.
- Guest message classification and response generation.
- Safety incident detection and restricted room management.
- Guest relocation planning.
- Duplicate event protection.
- API rate limiting and exponential backoff.
- Graceful shutdown and execution summaries.

## Technology Stack

Python, Requests, Pytest, REST APIs, python-dotenv.

## Setup

1. Create a Python virtual environment.
2. Install dependencies using `pip install -r requirements.txt`.
3. Create a `.env` file containing `HOTEL_API_URL` and `HOTEL_API_KEY`.
4. Start an active hotel practice session.
5. Execute `python -u main.py`.

## Testing

Run `python -m pytest -v` to execute the unit tests.

## Practice Results

The initial practice run processed 52 events, replied to 10 guest messages, dispatched 3 repairs and registered 1 incident.

## Current Limitations

Automatic guest relocation requires confirmation of the reassignment API. Guest request classification currently uses keyword-based rules.

## Author

Kumari Shalini Dwivedi