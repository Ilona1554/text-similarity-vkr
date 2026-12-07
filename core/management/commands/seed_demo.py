"""Демонстрационные данные для чистого развёртывания.

Создаёт 26 документов, 12 проверок с разными вердиктами и 4 отчёта,
чтобы на новом окружении (после деплоя) интерфейс был наполнен.
Команда идемпотентна: повторный запуск ничего не дублирует.
"""
from __future__ import annotations

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand

from accounts.models import User
from core.models import Feedback
from documents.models import Document
from documents.services import ingest_document
from ml.services import predict_pair
from reports.models import GeneratedReport
from reports.services import create_report
from similarity.models import Comparison
from similarity.service import compare_and_save

DOCUMENTS = [
    (
        "stavka",
        "Ключевая ставка и инфляция",
        "analyst",
        True,
        "Центральный банк повысил ключевую ставку до 16 процентов годовых. Решение принято "
        "на заседании совета директоров и вступает в силу с понедельника. Регулятор объясняет "
        "шаг необходимостью сдерживать инфляцию и стабилизировать курс рубля.",
    ),
    (
        "inflacija",
        "Инфляция в ноябре",
        "analyst",
        True,
        "Годовая инфляция в ноябре замедлилась до 7,2 процента. Продовольственные товары "
        "подорожали меньше, чем в октябре, а услуги сохранили рост. Аналитики ожидают "
        "постепенного возвращения показателя к целевым четырём процентам к концу следующего года.",
    ),
    (
        "promyshlennost",
        "Промышленное производство",
        "analyst",
        False,
        "Рост промышленного производства за квартал составил 3,1 процента. Обрабатывающие "
        "отрасли выросли на 4,5 процента, добыча полезных ископаемых осталась на прежнем "
        "уровне. Эксперты связывают динамику с внутренним спросом и государственным заказом.",
    ),
    (
        "bjudzhet",
        "Исполнение бюджета",
        "analyst",
        False,
        "Дефицит бюджета покрывается за счёт внутренних заимствований. Расходы выросли "
        "по социальным статьям, доходы поддержал нефтегазовый сектор. Министерство финансов "
        "подтверждает приверженность сбалансированной бюджетной политике.",
    ),
    (
        "ml_vvedenie",
        "Машинное обучение: введение",
        "user",
        True,
        "Машинное обучение — это класс методов, при которых модель выявляет закономерности "
        "в данных. Обучение бывает с учителем, без учителя и с подкреплением. Качество модели "
        "оценивают на отложенной выборке, чтобы избежать переобучения.",
    ),
    (
        "nlp_obzor",
        "Обработка естественного языка",
        "user",
        True,
        "Обработка естественного языка включает токенизацию, лемматизацию и векторное "
        "представление текста. Мешок слов и TF-IDF дают разреженные признаки, а эмбеддинги — "
        "плотные. Для сравнения документов применяют косинусную близость.",
    ),
    (
        "nlp_kratko",
        "Обработка текста: краткий конспект",
        "user",
        False,
        "Естественный язык обрабатывают по этапам: разбиение на токены, приведение слов "
        "к основе и построение векторов. Разреженные модели вроде TF-IDF просты и "
        "интерпретируемы, плотные эмбеддинги лучше улавливают смысл высказывания.",
    ),
    (
        "metriki",
        "Метрики классификации",
        "admin",
        True,
        "Точность показывает долю верных ответов, полнота — долю найденных положительных "
        "примеров. F1-мера объединяет точность и полноту, а ROC AUC оценивает качество "
        "ранжирования. Матрица ошибок помогает понять структуру промахов модели.",
    ),
    (
        "pereobuchenie",
        "Переобучение модели",
        "admin",
        False,
        "Переобучение возникает, когда модель запоминает обучающую выборку вместо общих "
        "закономерностей. Регуляризация, ранняя остановка и кросс-валидация снижают риск. "
        "Проверка на независимом наборе показывает реальное качество.",
    ),
    (
        "transformery",
        "Трансформеры",
        "admin",
        True,
        "Трансформер использует механизм внимания и обрабатывает последовательность "
        "параллельно. Позиционное кодирование сохраняет порядок слов, а многоголовое "
        "внимание выделяет разные типы связей. Модели на трансформерах лежат в основе "
        "современных эмбеддингов.",
    ),
    (
        "bert",
        "Модель BERT",
        "admin",
        False,
        "BERT обучается предсказывать пропущенные слова и различать пары предложений. "
        "Контекстные векторы учитывают окружение слова в предложении. Компактные версии "
        "модели подходят для работы на обычном процессоре без видеокарты.",
    ),
    (
        "bazy_dannyh",
        "Реляционные базы данных",
        "user",
        False,
        "Реляционная база хранит данные в таблицах со строками и столбцами. Нормализация "
        "устраняет дублирование и аномалии обновления. Внешние ключи поддерживают "
        "ссылочную целостность между таблицами.",
    ),
    (
        "sql_indeksy",
        "Индексы в SQL",
        "user",
        False,
        "Индекс ускоряет поиск по столбцу за счёт дополнительной структуры данных. "
        "Планировщик выбирает индекс, если это дешевле полного сканирования таблицы. "
        "Лишние индексы замедляют вставку и обновление записей.",
    ),
    (
        "django",
        "Архитектура Django",
        "analyst",
        True,
        "Django реализует архитектуру модель — шаблон — представление. Маршрутизатор "
        "связывает адрес с функцией обработки, а ORM переводит операции с объектами в SQL. "
        "Встроенная административная панель ускоряет работу с данными.",
    ),
    (
        "rest_api",
        "Принципы REST API",
        "analyst",
        False,
        "REST API опирается на ресурсы и методы HTTP. GET читает данные, POST создаёт, "
        "PUT и PATCH изменяют, DELETE удаляет. Формат JSON удобен для обмена и легко "
        "читается человеком.",
    ),
    (
        "testirovanie",
        "Виды тестирования",
        "admin",
        True,
        "Модульные тесты проверяют отдельные функции, интеграционные — взаимодействие "
        "компонентов. Негативные сценарии подтверждают корректную обработку ошибок. "
        "Регрессионный прогон защищает от повторного появления дефектов.",
    ),
    (
        "git",
        "Работа с Git",
        "user",
        False,
        "Git хранит историю изменений в виде коммитов. Ветки позволяют вести работу "
        "параллельно, а слияние объединяет результат. Осмысленные сообщения коммитов "
        "упрощают сопровождение проекта.",
    ),
    (
        "docker",
        "Контейнеризация",
        "analyst",
        False,
        "Контейнер упаковывает приложение вместе с зависимостями. Образ собирается "
        "по инструкции Dockerfile, а запуск выполняется одной командой. Контейнеры "
        "изолируют окружение и упрощают развёртывание.",
    ),
    (
        "bezopasnost",
        "Информационная безопасность",
        "admin",
        True,
        "Пароли хранят только в виде криптографических хешей с солью. Передача данных "
        "защищается протоколом HTTPS. Регулярное обновление зависимостей закрывает "
        "известные уязвимости.",
    ),
    (
        "seti",
        "Компьютерные сети",
        "user",
        False,
        "Протокол TCP гарантирует доставку и порядок пакетов, UDP таких гарантий не даёт. "
        "IP-адрес идентифицирует устройство, порт — приложение. Служба DNS переводит "
        "доменные имена в адреса.",
    ),
    (
        "sortirovka",
        "Алгоритмы сортировки",
        "admin",
        False,
        "Быстрая сортировка в среднем работает за время O(n log n). Сортировка слиянием "
        "устойчива и предсказуема, но требует дополнительной памяти. Выбор алгоритма "
        "зависит от объёма и характера данных.",
    ),
    (
        "struktury",
        "Структуры данных",
        "user",
        False,
        "Стек работает по принципу последним пришёл — первым вышел, очередь — наоборот. "
        "Хеш-таблица даёт быстрый доступ по ключу. Дерево поиска поддерживает "
        "упорядоченный обход элементов.",
    ),
    (
        "antiplagiat",
        "Проверка заимствований",
        "analyst",
        True,
        "Системы проверки заимствований сравнивают фрагменты текста с базой источников. "
        "Лексические метрики находят дословные совпадения, а обученные модели — пересказ. "
        "Итоговое решение принимает эксперт.",
    ),
    (
        "zaimstvovanija",
        "Методы поиска заимствований",
        "analyst",
        False,
        "Проверка заимствований сопоставляет проверяемый текст с коллекцией источников. "
        "Прямые совпадения выявляют по общим последовательностям слов, пересказ — "
        "по смысловой близости. Результат носит рекомендательный характер.",
    ),
    (
        "ekonomika",
        "Экономика предприятия",
        "analyst",
        False,
        "Себестоимость продукции складывается из прямых и косвенных затрат. Прибыль "
        "рассчитывают как разницу между выручкой и расходами. Рентабельность показывает "
        "отдачу на вложенные ресурсы.",
    ),
    (
        "agile",
        "Гибкая разработка",
        "user",
        False,
        "Гибкая разработка строится на коротких итерациях и обратной связи. Бэклог "
        "упорядочивает задачи по ценности, а демонстрации показывают результат заказчику. "
        "Команда регулярно пересматривает свои процессы.",
    ),
]

# (левый ключ, правый ключ, комментарий) — 12 проверок с разными вердиктами
PAIRS = [
    ("antiplagiat", "antiplagiat", "полное совпадение"),
    ("bazy_dannyh", "bazy_dannyh", "полное совпадение"),
    ("testirovanie", "testirovanie", "полное совпадение"),
    ("nlp_obzor", "nlp_kratko", "пересказ"),
    ("antiplagiat", "zaimstvovanija", "пересказ"),
    ("stavka", "inflacija", "тематическая близость"),
    ("ml_vvedenie", "metriki", "тематическая близость"),
    ("bjudzhet", "ekonomika", "тематическая близость"),
    ("stavka", "sortirovka", "разные тексты"),
    ("bazy_dannyh", "bezopasnost", "разные тексты"),
    ("django", "docker", "разные тексты"),
    ("struktury", "ekonomika", "разные тексты"),
]

REPORT_FORMATS = ["docx", "xlsx", "docx", "xlsx"]

FEEDBACK = [
    (
        "user",
        "Не скачивается отчёт в DOCX",
        "Сформировал отчёт по проверке, но файл не открывается в Word. Подскажите, в чём причина?",
        "new",
        "",
    ),
    (
        "analyst",
        "Добавить экспорт результата в PDF",
        "Для рассылки удобнее PDF. Планируется ли такой формат в архиве отчётов?",
        "in_progress",
        "Формат PDF в планах; пока можно сохранить DOCX в PDF средствами Word.",
    ),
    (
        "admin",
        "Порог вердикта для пересказа",
        "Проверил выборку: при пороге 0,65 модель уверенно отделяет пересказ. Оставляем значение?",
        "closed",
        "Порог согласован, зафиксирован в реестре модели и документации.",
    ),
]

# следы тестовых прогонов: проверки без осмысленных названий
NOISE_TITLES = {"", "Вставленный текст", "Текст 1", "Текст 2"}

TITLES = {key: title for key, title, *_rest in DOCUMENTS}


class Command(BaseCommand):
    help = "Заполняет базу демонстрационными документами, проверками и отчётами"

    def handle(self, *args, **options):
        users = {user.username: user for user in User.objects.all()}
        missing = {"admin", "analyst", "user"} - set(users)
        if missing:
            self.stderr.write(
                "Сначала выполните seed_roles; нет пользователей: " + ", ".join(sorted(missing))
            )
            return

        created_documents = self._seed_documents(users)
        documents = {
            document.title: document
            for document in Document.objects.filter(title__in=[item[1] for item in DOCUMENTS])
        }
        removed_noise = self._cleanup_noise_comparisons()
        created_comparisons = self._seed_comparisons(users, documents)
        created_reports = self._seed_reports()
        created_feedback = self._seed_feedback(users)

        self.stdout.write(
            self.style.SUCCESS(
                f"Демо-данные: документов +{created_documents}, "
                f"проверок +{created_comparisons}, отчётов +{created_reports}, "
                f"обращений +{created_feedback}. "
                f"Удалено тестовых проверок: {removed_noise}. "
                f"Всего: документов {Document.objects.count()}, "
                f"проверок {Comparison.objects.count()}, "
                f"отчётов {GeneratedReport.objects.count()}, "
                f"обращений {Feedback.objects.count()}."
            )
        )

    def _seed_documents(self, users) -> int:
        created = 0
        for key, title, username, is_corpus, text in DOCUMENTS:
            owner = users[username]
            if Document.objects.filter(owner=owner, title=title).exists():
                continue
            upload = SimpleUploadedFile(
                f"{key}.txt", text.encode("utf-8"), content_type="text/plain"
            )
            ingest_document(
                user=owner, uploaded_file=upload, title=title, is_corpus=is_corpus
            )
            created += 1
        return created

    def _seed_comparisons(self, users, documents) -> int:
        owners = [users["admin"], users["analyst"], users["user"]]
        created = 0
        for index, (left_key, right_key, _note) in enumerate(PAIRS):
            left = self._document_by_key(documents, left_key)
            right = self._document_by_key(documents, right_key)
            if left is None or right is None:
                continue

            owner = owners[index % len(owners)]
            if Comparison.objects.filter(
                owner=owner, left_title=left.title, right_title=right.title
            ).exists():
                continue

            probability, model = predict_pair(left.content, right.content)
            compare_and_save(
                owner=owner,
                left_text=left.content,
                right_text=right.content,
                left_title=left.title,
                right_title=right.title,
                left_document=left,
                right_document=right,
                probability=probability,
                model_used=model,
            )
            created += 1
        return created

    @staticmethod
    def _seed_feedback(users) -> int:
        created = 0
        for username, subject, message, status, response in FEEDBACK:
            owner = users[username]
            if Feedback.objects.filter(subject=subject).exists():
                continue
            Feedback.objects.create(
                user=owner,
                name=owner.display_name,
                email=f"{username}@example.com",
                subject=subject,
                message=message,
                status=status,
                response=response,
                processed_at=None,
            )
            created += 1
        return created

    @staticmethod
    def _cleanup_noise_comparisons() -> int:
        """Удалить проверки, оставшиеся от тестовых прогонов без названий."""
        noise = Comparison.objects.filter(
            left_title__in=NOISE_TITLES, right_title__in=NOISE_TITLES
        )
        count = noise.count()
        noise.delete()
        return count

    def _seed_reports(self) -> int:
        """Отчёты привязываются к осмысленным проверкам из набора PAIRS."""
        comparisons = self._curated_comparisons()[: len(REPORT_FORMATS)]
        created = 0
        for comparison, fmt in zip(comparisons, REPORT_FORMATS):
            if GeneratedReport.objects.filter(comparison=comparison, format=fmt).exists():
                continue
            create_report(comparison=comparison, fmt=fmt, owner=comparison.owner)
            created += 1
        return created

    @staticmethod
    def _curated_comparisons() -> list[Comparison]:
        result = []
        for left_key, right_key, _note in PAIRS:
            comparison = (
                Comparison.objects.filter(
                    left_title=TITLES[left_key], right_title=TITLES[right_key]
                )
                .order_by("id")
                .first()
            )
            if comparison is not None:
                result.append(comparison)
        return result

    @staticmethod
    def _document_by_key(documents, key: str) -> Document | None:
        title = next(item[1] for item in DOCUMENTS if item[0] == key)
        return documents.get(title)
