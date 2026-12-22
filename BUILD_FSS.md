# Сборка First System Sketch

Архив FSS_Sources.zip распаковывается в отдельный каталог. Все команды выполняют из его корня. Входные материалы находятся в docs/sections, docs/defense, model и diagrams. Для штатной сборки используются готовые итоговые пары SVG и PNG. При редактировании меняют текст Markdown и источники рисунков. Изменения непосредственно в DOCX при следующей генерации заменяются.

## Проверенная среда

Windows, Python 3 с python-docx 1.2.0, Pillow 13.0.0, pypdf 6.21.4 и pdfplumber 0.11.9, LibreOffice Writer 26.2.7.3, шрифты Times New Roman и Arial. В PATH нужны soffice и pdftoppm из Poppler. Для пути вне PATH задайте переменную SOFFICE с абсолютным путём к soffice.com. Требуется доступ на запись в каталог сборки. Макросы и запуск приложения учёта не требуются.

```powershell
python -m pip install python-docx==1.2.0 Pillow==13.0.0 pypdf==6.21.4 pdfplumber==0.11.9
python -B scripts/check_ledger.py
python -B scripts/build_fss.py
python -B scripts/render_pages.py
python -B scripts/verify_fss.py
```

Сборщик сначала создаёт модульные документы и получает число страниц, затем формирует содержание, общую работу и пособия. Экспорт PDF выполняет Writer из тех же DOCX. При изменении полей и шрифтов в Word обновите оглавление и проверьте разбивку повторно. Скрипт проверки требует ровно 16 файлов в submission и 20 в editable. Он создаёт чек-лист в review_package и четыре ZIP в release. Инженерный аудит и журнал решений в репозитории ведутся вручную.

Перед публикацией откройте листы modules*, book* и owner* в deliverables/fss_build. Увеличенные страницы находятся в inspect. Проверьте переходы, читаемость обозначений и отсутствие обрезанных полей. После изменения рисунков повторите экспорт всех документов. Разные версии конвертера могут давать различные переносы строк. Сравнивать следует содержание, порядок страниц, таблицы и рисунки. Время генерации не является частью критерия.

## Изменение рисунков

Для пересоздания иллюстраций потребуются Node.js со sharp и Python. В diagrams/src лежат редактируемые данные компоновки и экранов. Для схем учёта, внедрения и мобильных форм редактируемая геометрия задана в scripts/render_fss.py. Надписи, связи и размещение других схем задают соответствующие export_*.cjs, JSON и таблицы model. Для изменения отдельного SVG можно использовать векторный редактор и затем вызвать node scripts/raster_fss.cjs с именем рисунка без расширения. Изменение только SVG не обновляет изображение в Word.

```powershell
npm install --no-save sharp
node scripts/export_quality.cjs
node scripts/export_context.cjs
node scripts/export_bbv1.cjs
node scripts/export_bbv2.cjs
node scripts/export_deployment.cjs
node scripts/export_domain.cjs
node scripts/export_states.cjs
python -B scripts/render_fss.py
```

Для полной проверки истории решений и альтернатив используйте репозиторий проекта. В архив входят итоговые изображения. Экспортёры могут дополнительно построить альтернативы, которые в комплект сдачи не попадают.
