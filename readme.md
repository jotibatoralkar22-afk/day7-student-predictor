# Student Performance Prediction System

A Flask web application that predicts whether a student is likely to **Pass**, **Fail**, or **Needs Improvement** based on academic and attendance information.

## Screenshots

### Home page

![Home page showing student records](assets/home.png)

### Dashboard

![Dashboard showing prediction statistics](assets/dashboard.png)

## Features

- Add, view, edit and delete student records
- Automatic prediction using a machine learning model
- Search by student name or roll number
- Filter by prediction category
- Pagination
- Dashboard with counts and percentages for each category
- Rule-based chatbot for study advice and result explanations

## Tech stack

- Python and Flask
- SQLite
- Bootstrap 5
- scikit-learn (Random Forest)

## Input features

| Feature                 | Range    |
| ----------------------- | -------- |
| Attendance percentage   | 0 to 100 |
| Internal marks          | 0 to 100 |
| Assignment completion   | 0 to 100 |
| Study hours per day     | 0 to 24  |
| Previous semester marks | 0 to 100 |

Student name and roll number identify each record and are not used for prediction.

## Project structure

```
project/
├── app.py
├── model.py
├── model.pkl          (created by model.py)
├── db.sqlite          (created by app.py)
├── requirements.txt
├── README.md
├── assets/
│   ├── home.png
│   └── dashboard.png
└── templates/
    ├── base.html
    ├── index.html
    ├── form.html
    ├── dashboard.html
    ├── chat.html
    └── about.html
```

## Installation

```bash
pip install -r requirements.txt
python model.py
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## Chatbot examples

- How can I improve my attendance?
- Why was R101 predicted to fail?

## Limitations

The model is trained on synthetic data, so predictions are for demonstration only.