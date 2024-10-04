# Competency Analysis Project

Project implemented for the Final Graduation Project during the Bachelor's degree in Computer Engineering.

This repository contains the implementation of data processing collected from the [data collection interface](https://analise-competencias.vercel.app/), whose code is publicly available [in this repository](https://github.com/Levi-Magny/Analise-Competencias). The data is hosted on a BaaS system called [Railway](https://railway.app/), and the API source code is maintained [in this repository](https://github.com/Levi-Magny/Analise-Competencias-API).

## Getting Started

To get a local copy up and running, follow these steps:

### Prerequisites

Make sure you have Python installed on your machine. You can download it from [python.org](https://www.python.org/downloads/).

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/Levi-Magny/Analise-Competencias.git
   ```
2. Navigate to the project directory:
   ```bash
   cd Analise-Competencias
   ```
3. (Optional) Create a virtual environment and activate it:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows use `venv\Scripts\activate`
    ```
4. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Code

To execute the code, run the following command:
```bash
python src/main.py
```

### Running Tests

To execute the tests, follow these steps:

1. Enter the Test folder in a terminal:
    ```bash
    cd Test
    ```
2. Execute the command:
    ```bash
    pytest
    ```

