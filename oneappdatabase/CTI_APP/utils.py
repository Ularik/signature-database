import csv
from django.http import HttpResponse


def get_file(
        file_name: str,
        title: str,
        data_list: list[str]
) -> HttpResponse:
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{file_name}.csv"'

    # Устанавливаем кодировку для CSV
    response.write('\ufeff'.encode('utf-8'))  # Добавляем BOM для поддержки UTF-8 в Excel
    writer = csv.writer(response, delimiter=';', quoting=csv.QUOTE_ALL)

    # Заголовки столбцов
    writer.writerow([f"{title}"])
    for log in data_list:
        writer.writerow([log])

    return response