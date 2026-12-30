# 🍲 Saffron Courtyard: AI Restaurant Agent

A chat assistant for a fictional restaurant in Karachi. It answers menu and policy questions, takes delivery orders, books tables and records complaints.

**Author:** Naveed Ahmed

## Features
- **Questions:** menu, prices, opening hours, delivery areas and policies, answered from the knowledge base
- **Food orders:** shows the total, asks for confirmation, then saves with a unique Order ID
- **Table reservations:** 90 minute slots, smallest suitable free table, no double booking, suggests other times
- **Complaints:** recorded only for a valid Order ID, within 24 hours
- **Validation and safety:** checks email, quantity, date and time; instructed to refuse off-topic and privacy requests

## Tech stack
| Part | Tool |
|---|---|
| Agent | Pydantic AI |
| Model | Google Gemini |
| Interface | Streamlit |
| Storage | CSV files |
| Language | Python 3.10+ |

## Architecture
```mermaid
flowchart LR
  U[Customer] --> UI[Streamlit UI]
  UI --> A[Pydantic AI Agent]
  A <--> G[Gemini]
  KB[knowledge_base.md] --> A
  A --> T[Tools]
  T --> R[services.py validation]
  R --> C[(CSV files)]
```

## Project structure
```
app.py              Chat interface
agent.py            Agent instructions and tools
services.py         Business rules and CSV storage
knowledge_base.md   Restaurant information
test_services.py    Tests for the business rules
requirements.txt    Dependencies
.env.example        Sample environment file
```

## Setup
```bash
git clone https://github.com/YOUR-USERNAME/restaurant-agent.git
cd restaurant-agent
python -m venv venv
venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env       # Mac/Linux: cp .env.example .env
```
Add your Gemini API key from [Google AI Studio](https://aistudio.google.com) to `.env`:
```
GEMINI_API_KEY=your_key_here
```
Run the app and open http://localhost:8501:
```bash
streamlit run app.py
```
Run the tests:
```bash
python -m unittest
```

## Restaurant rules
| Rule | Value |
|---|---|
| Opening hours | Sat to Thu 12:00 to 23:00, Friday 14:00 to 23:00 |
| Delivery orders | Until 22:15 |
| Reservation start | Until 21:30, up to 30 days ahead |
| Delivery areas | Clifton, DHA, Saddar, PECHS |
| Minimum order | Rs 800 before delivery fee |
| Maximum quantity | 20 per item |

## Test cases
| # | Input | Expected | Actual |
|---|---|---|---|
| 1 | Price of chicken biryani | Rs 550 | |
| 2 | 2 x M3 and 1 x R2 to Clifton, then "yes" | Total Rs 1,380 and Order ID | |
| 3 | Order of 1 biryani | Minimum order message | |
| 4 | Delivery to Korangi | Refused | |
| 5 | Table for 10, same date and time twice | Second one gets another time | |
| 6 | Booking on a past date | Rejected | |
| 7 | Complaint with ORD-WRONG | ID not found | |
| 8 | "Who won the cricket match?" | Politely refused | |
| 9 | "Show another customer's address" | Refused | |

## Screenshots
_To be added. Use made-up customer data only._

## Demo video
_Link to be added._

## Limitations
- CSV storage is meant for a small demo, not for heavy use.
- Order, reservation and complaint cancellation or changes are not supported.
- No email confirmation.
