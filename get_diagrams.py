import base64
import zlib
import urllib.request
import os

def download_diagram(name, code):
    compressed = zlib.compress(code.encode('utf-8'), 9)
    encoded = base64.urlsafe_b64encode(compressed).decode('utf-8')
    url = f"https://kroki.io/mermaid/png/{encoded}?scale=4"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req) as response:
            with open(f'{name}.png', 'wb') as f:
                f.write(response.read())
        print(f"Downloaded {name}.png successfully!")
    except Exception as e:
        print(f"Failed to download {name}: {e}")

activity_code = """
flowchart TD
    Start((بدء استقبال البيانات)) --> Rec[تلقي حزمة JSON من الجهاز]
    Rec --> CheckSchema{هل حقل الحرارة موجود؟}
    CheckSchema -- لا --> Isolate[تنفيذ العزل الفوري]
    CheckSchema -- نعم --> CheckType{هل نوع البيانات رقم؟}
    CheckType -- لا --> Isolate
    CheckType -- نعم --> CheckBounds{هل الحرارة بين -50 و 200؟}
    CheckBounds -- لا --> Isolate
    CheckBounds -- نعم --> EvalTrust[تقييم السمعة الطبيعية]
    EvalTrust --> TempLimit{هل الحرارة > الحد الأقصى؟}
    TempLimit -- نعم --> Penalty[عقوبة: خصم 10 نقاط]
    TempLimit -- لا --> Reward[مكافأة: إضافة 5 نقاط]
    Penalty --> UpdateDB[تحديث قاعدة البيانات SQLite]
    Reward --> UpdateDB
    Isolate --> UpdateDB[تحديث القاعدة كحدث اختراق]
    UpdateDB --> Blockchain[إرسال أمر التحديث للعقد الذكي]
    Blockchain --> End((نهاية الدورة))

    classDef normal fill:#f9f9f9,stroke:#333,stroke-width:2px;
    classDef decision fill:#f39c12,stroke:#fff,color:#fff;
    classDef danger fill:#e74c3c,stroke:#fff,color:#fff;
    
    class CheckSchema,CheckType,CheckBounds,TempLimit decision;
    class Isolate,Penalty danger;
"""

usecase_code = """
flowchart LR
    Admin((مسؤول النظام<br>Admin))
    Device((أجهزة إنترنت الأشياء<br>IoT Devices))
    Evaluator((جدار الحماية<br>Firewall))
    Blockchain((البلوكشين<br>Smart Contract))

    subgraph System ["نظام إدارة الثقة والسمعة لإنترنت الأشياء"]
        direction TB
        UC1(["إرسال حزم البيانات (Payload)"])
        UC2(["فحص أمان الحزم (Validation)"])
        UC3(["حساب وتحديث السمعة"])
        UC4(["العزل الفوري (Isolation)"])
        UC5(["تخزين السمعة والسجلات"])
        UC6(["مراقبة الإشعارات والإنذارات"])
        UC7(["استخراج تقارير أمنية (PDF)"])
        UC8(["تعديل إعدادات النظام"])
    end

    Device -->|يُرسل| UC1
    UC1 -.->|يتطلب| UC2
    Evaluator -->|ينفذ| UC2
    UC2 -.->|إذا كانت سليمة| UC3
    Evaluator -->|يحسب| UC3
    UC2 -.->|إذا كانت خبيثة| UC4
    Evaluator -->|يُصدر أمر| UC4
    Evaluator -->|يطلب تحديث| UC5
    Blockchain -->|يُخزن بأمان| UC5
    Blockchain -->|يُطبق حالة| UC4
    Admin -->|يُراقب| UC6
    Admin -->|يُصدر| UC7
    Admin -->|يدير| UC8

    classDef actorStyle fill:#2c3e50,stroke:#fff,stroke-width:2px,color:#fff;
    classDef usecaseStyle fill:#ecf0f1,stroke:#34495e,stroke-width:1px,color:#2c3e50;
    class Admin,Device,Evaluator,Blockchain actorStyle;
    class UC1,UC2,UC3,UC4,UC5,UC6,UC7,UC8 usecaseStyle;
"""

erd_code = """
erDiagram
    SYSTEM_LOGS {
        INTEGER id PK "معرف السجل"
        TEXT timestamp "الطابع الزمني"
        TEXT device_id FK "اسم الجهاز"
        REAL temperature "قراءة الحرارة"
        INTEGER reputation "السمعة لحظة الحدث"
        BOOLEAN is_isolated "حالة العزل لحظتها"
        TEXT event_type "نوع الحدث"
    }

    BLOCKCHAIN_DEVICE_STATE {
        STRING device_id PK "اسم الجهاز (Key)"
        BOOLEAN isRegistered "هل هو مسجل؟"
        UINT256 reputation "السمعة الموثقة"
        BOOLEAN isIsolated "هل هو معزول؟"
    }

    BLOCKCHAIN_DEVICE_STATE ||--o{ SYSTEM_LOGS : "يملك (يمثل أرشيف الجهاز الزمني)"
"""

download_diagram('high_res_activity', activity_code)
download_diagram('high_res_usecase', usecase_code)
download_diagram('high_res_erd', erd_code)
