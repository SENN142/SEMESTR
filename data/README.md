# Источник данных

Aditya Desai — 100,000 UK Used Car Data set.
Источник: https://www.kaggle.com/datasets/adityadesai13/used-car-dataset-ford-and-mercedes
Лицензия: CC0 1.0 Public Domain (подтверждена метаданными Kaggle API).
Последнее обновление источника: 4 июля 2020 года. Это исторические цены объявлений,
а не цены сделок и не текущие цены на российском рынке.

Исходный архив: https://www.kaggle.com/api/v1/datasets/download/adityadesai13/used-car-dataset-ford-and-mercedes
Сохранён без изменений: uk-used-cars.zip.
SHA-256: 1F1B849D2BF44D084CBC1306477CFEC878D7B713DC38DB93DCFFBEA86F9371F5

Используются 9 очищенных файлов производителей (Audi, BMW, Ford, Hyundai, Mercedes-Benz,
Skoda, Toyota, Vauxhall, Volkswagen), 99 187 строк. Отдельные focus/cclass и неочищенные
версии не используются, чтобы не повторять объявления.

Целевая переменная price — цена в фунтах стерлингов (GBP).
Признаки: объединённые марка и модель (из имени CSV и model), fuelType, transmission,
year, mileage (мили переведены в км по коэффициенту 1.609344), engineSize (литры).
Пропуски и точные дубликаты удаляются; отобраны автомобили регистрации 2000–2020
годов, пробег до 520 000 км, двигатель 0–6,6 л и положительная цена.
Нулевой объём передаётся как в исходных данных; это может означать электромобиль
или отсутствие сведений. Данные не содержат VIN и точной даты каждого объявления.
