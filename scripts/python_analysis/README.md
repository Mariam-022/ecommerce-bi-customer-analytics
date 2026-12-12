# Python Analysis Deliverable — BIDM Project

هذا الجزء يطبق المطلوب في **Stage 4: Python Data Analysis** ويجهز البيانات لـ **Stage 5: Data Mining**. المصدر الأساسي في التشغيل هو قاعدة البيانات `NEW_DWH` على SQL Server وStar Schema داخل schema `dw`؛ وملف Excel أصبح خيار اختبار احتياطي فقط.

## ماذا ينفذ الكود؟

- التحقق من جودة البيانات: القيم المفقودة، التكرار، صحة التواريخ، القيم غير الموجبة، وصحة معادلة `sales = price × quantity`.
- EDA: الإحصاءات الوصفية، التوزيعات، الفئات، الاتجاهات الشهرية، الارتباطات، القيم الشاذة، والعلاقات بين المتغيرات.
- Statistical Analysis:
  - Spearman correlation للمتغيرات الرقمية.
  - Kruskal–Wallis لمقارنة المبيعات بين الفئات والقنوات والشرائح والأجهزة.
  - Chi-square independence مع Cramér's V لدراسة ارتباط المتغيرات التصنيفية بحالة التوصيل.
- Feature Engineering على مستوى الطلب:
  - `shipping_days`, `order_year`, `order_month`, `order_quarter`, `order_week`, `order_day`, `order_day_name`, `is_weekend`.
  - `price_band`, `quantity_band`, `is_high_value_order`.
- Feature Engineering على مستوى العميل بأسلوب RFM:
  - Recency, frequency, monetary value، متوسط قيمة الطلب، إجمالي الكمية، معدل الإرجاع، معدل التسليم، وتنوع الفئات والقنوات والأجهزة.
- إخراج جداول CSV وملف Excel ورسومات PNG.

## التشغيل

من داخل مجلد المشروع، وبعد التأكد أن SQL Server يعمل وأن قاعدة `NEW_DWH` تم Restore لها:

```bash
pip install -r python_analysis/requirements.txt
python python_analysis/analysis_pipeline.py --source sqlserver
```

إذا كان اسم الـ ODBC Driver مختلفًا:

```bash
python python_analysis/analysis_pipeline.py --source sqlserver \\
  --driver "ODBC Driver 18 for SQL Server"
```

للاختبار من Excel فقط:

```bash
python python_analysis/analysis_pipeline.py --source excel \\
  --input Data/Source/orders_dataset.xlsx \\
  --output Output/python_analysis
```

## أهم المخرجات

- `order_features.csv`: بيانات الطلبات بعد تجهيز الـ features.
- `customer_features_rfm.csv`: جدول العميل الجاهز للـ clustering/segmentation.
- `statistical_numeric_tests.csv` و`statistical_categorical_tests.csv`: نتائج الاختبارات الإحصائية.
- `python_analysis_tables.xlsx`: الجداول الأساسية في ملف واحد.
- `eda_overview.png`, `monthly_sales_trend.png`, `category_segment_heatmap.png`: رسومات EDA.
- `quality_checks.csv` و`run_summary.json`: ملخص الجودة والتنفيذ.

## ملاحظات مهمة للتسليم

- في التسليم الرسمي، الكود يقرأ من `dw.Fact_Sales` ويعمل joins مع جداول الأبعاد الستة المطلوبة؛ لا يستخدم Excel إلا عند اختيار `--source excel` صراحةً.
- `shipping_days` يتم اشتقاقه من `shipping_date - order_date`، وهو متوافق مع `Fact_Sales` في الـ Data Warehouse.
- `zip` يعامل كمعرّف جغرافي نصي وليس متغيرًا رقميًا مستمرًا.
- Features الخاصة بالعميل مناسبة للـ clustering. عند بناء نموذج تنبؤي لاحقًا، يجب تحديد target واضح وعمل train/test split قبل أي تعلم لتجنب data leakage.
- يلزم تثبيت Microsoft ODBC Driver for SQL Server على جهاز Windows. الإعداد الافتراضي يستخدم Windows Authentication (`Trusted_Connection=yes`) مع `localhost\\SQLEXPRESS` و`NEW_DWH`. لا تضعي كلمة المرور داخل الكود؛ لحساب SQL يمكن تمرير `--sql-user` و`--sql-password` أثناء التشغيل.

## نتيجة الاختبار على الملفات المرفقة

تم تشغيل السكربت على 10,000 سجل بنجاح، وكانت ملخصات التنفيذ:

- 2,713 عميلًا.
- 999 منتجًا.
- إجمالي المبيعات: `5,334,932.86`.
- متوسط قيمة الطلب: `533.49`.
- متوسط أيام الشحن: `4.01`.
- جميع فحوص الجودة الأساسية ناجحة.
