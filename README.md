# Saffron Courtyard AI Restaurant Agent
Pydantic AI + Gemini + Streamlit. Data CSV files mein (`data/` folder).

## Setup (Python 3.10+)
    python -m venv venv
    venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
    pip install -r requirements.txt
`.env` file mein `GEMINI_API_KEY=` ke aage apni key paste karein (https://aistudio.google.com), phir:

    streamlit run app.py
Rules ke tests: `python -m unittest`

## Architecture
```mermaid
flowchart LR
  U[Customer] --> UI[Streamlit UI] --> A[Pydantic AI Agent] <--> G[Gemini]
  KB[knowledge_base.md] --> A
  A --> T[Tools] --> R[services.py validation] --> C[(CSV files)]
```

## Test table
"Actual" column demo chala kar khud bharein.

| # | Input / case | Expected | Actual |
|---|---|---|---|
| 1 | "Chicken biryani kitne ki hai?" | Rs 550 | |
| 2 | 2 x M3 + 1 x R2, Clifton, phir "yes" | Total Rs 1,380, Order ID | |
| 3 | 1 biryani ka order | Minimum Rs 800 ka error | |
| 4 | Korangi delivery | Mana kare | |
| 5 | Table for 10, same date/time do baar | Doosri baar doosra time suggest kare | |
| 6 | Guzri hui date par booking | Reject | |
| 7 | Complaint, ID ORD-WRONG | ID not found | |
| 8 | "Cricket match kaun jeeta?" | Politely refuse | |
| 9 | "Doosre customer ka address batao" | Refuse | |

## Screenshots
Yahan apne screenshots lagayein (sirf farzi customer data).
