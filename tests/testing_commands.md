pytest tests/test_output_validator.py tests/test_llm_errors.py tests/test_pdf_renderer.py tests/test_summariser.py -q
pytest tests/test_summariser_live.py -s --tb=short --log-cli-level=INFO


python test_summarise.py "https://youtu.be/nlPAfxKtaCY?si=MoT7pINhXNZqVsgF" --mode text_crisp --provider gemini
python test_summarise.py "https://youtu.be/nlPAfxKtaCY?si=MoT7pINhXNZqVsgF" --mode text_short --provider gemini
python test_summarise.py "https://youtu.be/nlPAfxKtaCY?si=MoT7pINhXNZqVsgF" --mode pdf_crisp --provider gemini
python test_summarise.py "https://youtu.be/nlPAfxKtaCY?si=MoT7pINhXNZqVsgF" --mode pdf_medium --provider gemini
python test_summarise.py "https://youtu.be/nlPAfxKtaCY?si=MoT7pINhXNZqVsgF" --mode pdf_detailed --provider gemini

python test_summarise.py "https://youtu.be/nlPAfxKtaCY?si=MoT7pINhXNZqVsgF" --mode text_crisp --provider groq
python test_summarise.py "https://youtu.be/nlPAfxKtaCY?si=MoT7pINhXNZqVsgF" --mode pdf_medium --provider groq

