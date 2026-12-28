FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=practices practice_3_1 ./practice_3_1
COPY --from=practices practice_3_2 ./practice_3_2
COPY --from=reports mkdocs.yml docs_sources.py /reports/
COPY --from=reports reports/index.md /reports/reports/index.md
COPY --from=reports laboratory_work_1/docs /reports/laboratory_work_1/docs
COPY --from=reports laboratory_work_2/docs /reports/laboratory_work_2/docs
COPY docs /reports/laboratory_work_3/docs
COPY --from=reports laboratory_work_4/docs /reports/laboratory_work_4/docs
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]
