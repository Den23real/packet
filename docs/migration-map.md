# Сохранение адресов при замене исходного сайта

Это карта для настройки серверных перенаправлений после согласования публикации, а не включённая конфигурация хостинга. Итоговый origin должен соответствовать рабочему сертификату и canonical. Сейчас сайт проекта рассчитан на `http://upakovka-vrn.ru`; после включения HTTPS обновить все адреса согласованно.

Пути ниже найдены в навигации исходного сайта. До переезда дополнить список URL из Яндекс Вебмастера, Search Console и логов сервера: навигация не даёт полного списка индексируемых публикаций.

| Старый путь | Новый путь | Действие |
| --- | --- | --- |
| `/` | `/` | Сохранить 200 |
| `/index.html` | `/` | 301; canonical главной уже указывает `/` |
| `/pakety-fasovka.html` | `/pakety-fasovka.html` | Сохранить 200 |
| `/pakety-majka.html` | `/pakety-majka.html` | Сохранить 200 |
| `/meshki-musornye.html` | `/meshki-musornye.html` | Сохранить 200 |
| `/kontakt` и `/kontakt/` | `/contacts.html` | 301 |
| `/forma-obratnoj-svyazi.html` | `/contacts.html` | 301 |
| `/katalog-tovarov` и `/katalog-tovarov/` | `/catalog.html` | 301 |
| `/katalog-tovarov/pakety` | `/catalog.html` | 301 |
| `/katalog-tovarov/pakety/pakety-fasovochnye` | `/pakety-fasovka.html` | 301 |
| `/katalog-tovarov/pakety/pakety-majka` | `/pakety-majka.html` | 301 |
| `/katalog-tovarov/pakety/meshki-dlya-musora` | `/meshki-musornye.html` | 301 |
| `/katalog-tovarov/odnorazovaja-posuda` | `/odnorazovaya-posuda.html` | 301 |
| `/katalog-tovarov/odnorazovaja-posuda/kontejnery-konditerskie` | `/konteynery.html` | 301 |
| `/katalog-tovarov/odnorazovaja-posuda/vedra-pishhevye` | `/konteynery.html` | 301 |
| `/katalog-tovarov/odnorazovaja-posuda/tarelki-plastikovye` | `/odnorazovaya-posuda.html#tableware` | 301 |
| `/katalog-tovarov/odnorazovaja-posuda/stakany-chashki-ryumki` | `/odnorazovaya-posuda.html#tableware` | 301 |
| `/katalog-tovarov/odnorazovaja-posuda/stolovye-pribory` | `/odnorazovaya-posuda.html#tableware` | 301 |
| `/katalog-tovarov/odnorazovaja-posuda/pergament-folga` | `/pishchevaya-plenka.html` | 301 |
| `/katalog-tovarov/odnorazovaja-posuda/salfetki-bumaga` | `/salfetki-bumaga.html` | 301 |
| `/katalog-tovarov/plenka` | `/pishchevaya-plenka.html` | 301 |
| `/katalog-tovarov/klejkie-lenty` | `/klejkie-lenty.html` | 301 |
| `/katalog-tovarov/xoztovary` | `/hoztovary.html` | 301 |
| `/paket-vyrubnoj.html`, `/pakety-s-petlevoj-ruchkoj.html` | `/pakety-s-ruchkami.html` | 301 после проверки, что показанные раньше образцы больше не нужны |
| `/katalog-tovarov/pakety/pakety-s-vyrubnoj-ruchkoj`, `/katalog-tovarov/pakety/pakety-s-petlevoj-ruchkoj`, `/katalog-tovarov/pakety/pakety-s-plastikovoj-ruchkoj`, `/katalog-tovarov/pakety/plastikovye-sumki`, `/katalog-tovarov/pakety/sumki-xozyajstvennye` | `/pakety-s-ruchkami.html` | 301 |
| `/category/news`, публикации новостей | Решить после инвентаризации | Сохранить полезные публикации либо перенести с точным 301; не направлять всё на главную |
| `/category/obrazec/*` | Решить после инвентаризации образцов | Сохранить ценные галереи либо сопоставить с реальным содержимым новой категории |
| `/katalog-tovarov/posuda` и дочерние разделы | `/posuda.html` | 301 |
| `/katalog-tovarov/podarki-i-suveniry` | `/podarki-i-suveniry.html` | 301 |
| `/price/price-paket.xls` | Сохранить или заменить утверждённым файлом | Не перенаправлять бинарный прайс на HTML без решения владельца |
| `/wp-content/uploads/*` | Сохранить востребованные файлы и ссылки | Восемь фото перенесены локально; остальные старые изображения нужно инвентаризировать |

Для старых путей без расширения учесть вариант с завершающим `/`. Фрагмент после `#` — прокрутка для посетителя, а не отдельная индексируемая страница.

Проверки перед переключением: резервная копия → тестовая среда → HTTPS → точечные 301 → конечный 200 → отсутствие циклов и цепочек → sitemap → отправка на переобход. При HTTP→HTTPS перенаправлять сразу на конечный адрес. Реальные клики по старым путям должны приводить к релевантной странице.

Источники: [Яндекс: смена структуры и дизайна](https://yandex.ru/support/webmaster/ru/recommendations/changing-site-structure), [Google: перенос с изменением URL](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes).
