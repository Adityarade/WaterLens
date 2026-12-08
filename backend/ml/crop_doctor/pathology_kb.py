"""Canonical crop leaf pathology classes and multilingual treatment knowledge base."""

from typing import Dict, List, Tuple

PATHOLOGY_CLASSES: List[str] = [
    "healthy",
    "early_blight",
    "leaf_rust",
    "yellow_mosaic",
    "powdery_mildew",
    "leaf_curl_pest",
]

PATHOLOGY_KB: Dict[str, Dict] = {
    "healthy": {
        "scientific_name": "Healthy Foliage (Optimal Chlorophyll)",
        "severity": "none",
        "translations": {
            "en": {
                "disease": "Healthy Crop Foliage (No Disease Detected)",
                "diagnosis": "Deep Vision CNN confirms **Healthy Foliage** with uniform chlorophyll distribution and no necrotic lesions, rust pustules, or fungal mycelia.",
                "measures": [
                    "Maintain current precision drip irrigation schedule via WaterLens RL Agent.",
                    "Continue routine weekly leaf inspection and balanced NPK fertigation.",
                    "Keep field borders weed-free to prevent vector migration."
                ],
            },
            "hi": {
                "disease": "स्वस्थ फसल पत्तियां (कोई रोग नहीं)",
                "diagnosis": "डीप विज़न CNN ने **स्वस्थ पत्तियों** की पुष्टि की है। पत्तियों में क्लोरोफिल संतुलित है और कोई धब्बे या फफूंद नहीं हैं।",
                "measures": [
                    "WaterLens RL एजेंट के अनुसार नियमित ड्रिप सिंचाई जारी रखें।",
                    "साप्ताहिक फसल निरीक्षण और संतुलित NPK खाद प्रबंधन बनाए रखें।",
                    "खेत की मेड़ों को खरपतवार मुक्त रखें ताकि कीट न आएं।"
                ],
            },
            "mr": {
                "disease": "निरोगी पीक पाने (कोणताही रोग नाही)",
                "diagnosis": "डीप व्हिजन CNN ने **निरोगी पानांची** पुष्टी केली आहे. पानांमध्ये हरितद्रव्य योग्य असून कोणतेही डाग किंवा बुरशी आढळली नाही.",
                "measures": [
                    "WaterLens RL एजंटच्या सल्ल्यानुसार नियमित ठिबक सिंचन सुरू ठेवा.",
                    "आठवड्यातून एकदा पिकाची पाहणी करा आणि संतुलित NPK खते द्या.",
                    "किडींचा प्रसार टाळण्यासाठी शेताचे बांध तणमुक्त ठेवा."
                ],
            },
            "es": {
                "disease": "Follaje Sano (Sin Enfermedades Detectadas)",
                "diagnosis": "La red CNN confirma **Follaje Sano** con distribución uniforme de clorofila y ausencia de lesiones necróticas o pústulas.",
                "measures": [
                    "Mantener el programa actual de riego por goteo del agente RL de WaterLens.",
                    "Continuar la inspección semanal y fertirrigación NPK equilibrada.",
                    "Mantener los bordes del cultivo libres de malezas."
                ],
            },
        },
    },
    "early_blight": {
        "scientific_name": "Alternaria solani",
        "severity": "high",
        "translations": {
            "en": {
                "disease": "Early Blight (Alternaria solani)",
                "diagnosis": "Deep Vision CNN detects **Early Blight (Alternaria solani)** characterized by dark brown concentric target-board lesions and surrounding chlorotic halos.",
                "measures": [
                    "Spray Mancozeb 75% WP (2.5 g/L) or Azoxystrobin 23% SC (1 ml/L) at 10-day intervals.",
                    "Prune and destroy heavily infected lower leaves away from the field.",
                    "Switch from overhead sprinklers to precision drip irrigation to keep canopy dry."
                ],
            },
            "hi": {
                "disease": "अर्ली ब्लाइट / झुलसा रोग (Alternaria solani)",
                "diagnosis": "डीप विज़न CNN ने **अर्ली ब्लाइट (Alternaria solani)** की पहचान की है, जिसमें गहरे भूरे गोलाकार छल्ले और पीला घेरा दिखाई देता है।",
                "measures": [
                    "मैंकोज़ेब 75% WP (2.5 ग्राम/लीटर) या एज़ोक्सीस्ट्रोबिन 23% SC (1 मिली/लीटर) का छिड़काव करें।",
                    "अधिक संक्रमित निचली पत्तियों को तोड़कर खेत से बाहर नष्ट करें।",
                    "पत्तियों को सूखा रखने के लिए स्प्रिंकलर के बजाय ड्रिप सिंचाई का उपयोग करें।"
                ],
            },
            "mr": {
                "disease": "करपा रोग / अर्ली ब्लाईट (Alternaria solani)",
                "diagnosis": "डीप व्हिजन CNN ने **करपा रोग (Alternaria solani)** ओळखला आहे, ज्यामध्ये पानांवर गोलाकार तपकिरी डाग आणि पिवळे कडे दिसतात.",
                "measures": [
                    "मॅन्कोझेब 75% WP (2.5 ग्रॅम/लिटर) किंवा अझोक्सीस्ट्रोबिन 23% SC (1 मिली/लिटर) फवारणी करा.",
                    "जास्त रोगट झालेली खालची पाने काढून शेताबाहेर नष्ट करा.",
                    "पाने कोरडी राहण्यासाठी ठिबक सिंचनाचा वापर करा."
                ],
            },
            "es": {
                "disease": "Tizón Temprano (Alternaria solani)",
                "diagnosis": "La red CNN detecta **Tizón Temprano (Alternaria solani)** con lesiones concéntricas marrón oscuro y halos amarillos.",
                "measures": [
                    "Aplicar Mancozeb 75% WP (2.5 g/L) o Azoxystrobin 23% SC (1 ml/L).",
                    "Podar y retirar del campo las hojas inferiores muy infectadas.",
                    "Utilizar riego por goteo para mantener seco el follaje."
                ],
            },
        },
    },
    "leaf_rust": {
        "scientific_name": "Puccinia triticina / Phakopsora",
        "severity": "high",
        "translations": {
            "en": {
                "disease": "Leaf Rust (Puccinia Fungal Pustules)",
                "diagnosis": "Deep Vision CNN detects **Leaf Rust** indicated by scattered orange-brown uredinial pustules and reddish necrotic spotting across the leaf blade.",
                "measures": [
                    "Apply Propiconazole 25% EC (1 ml/L) or Tebuconazole 25.9% EC (1.5 ml/L) immediately.",
                    "Avoid excessive nitrogen top-dressing which softens foliage and accelerates rust.",
                    "Schedule irrigation during early morning hours so leaves dry rapidly."
                ],
            },
            "hi": {
                "disease": "तांबेरा / लीफ रस्ट रोग (Puccinia spp.)",
                "diagnosis": "डीप विज़न CNN ने **लीफ रस्ट (तांबेरा रोग)** की पहचान की है, जिसमें पत्तियों पर नारंगी-भूरे उभरे हुए फफूंद दाने दिखते हैं।",
                "measures": [
                    "तुरंत प्रोपिकोनाज़ोल 25% EC (1 मिली/लीटर) या टेबुकोनाज़ोल (1.5 मिली/लीटर) का छिड़काव करें।",
                    "अत्यधिक नाइट्रोजन/यूरिया खाद देने से बचें।",
                    "सुबह के समय सिंचाई करें ताकि धूप में पत्तियां जल्दी सूख जाएं।"
                ],
            },
            "mr": {
                "disease": "तांबेरा रोग / लीफ रस्ट (Puccinia spp.)",
                "diagnosis": "डीप व्हिजन CNN ने **तांबेरा रोग (Leaf Rust)** ओळखला आहे, ज्यामध्ये पानांवर तांबूस-नारंगी पुरळ दिसतात.",
                "measures": [
                    "तात्काळ प्रोपिकोनाझोल 25% EC (1 मिली/लिटर) किंवा टेब्युकोनाझोल (1.5 मिली/लिटर) फवारा.",
                    "अतिरिक्त नायट्रोजन (युरिया) खत देणे टाळा.",
                    "पाने लवकर सुकण्यासाठी सकाळच्या वेळेतच पाणी द्या."
                ],
            },
            "es": {
                "disease": "Roya de la Hoja (Puccinia spp.)",
                "diagnosis": "La red CNN detecta **Roya de la Hoja** caracterizada por pústulas anaranjado-marrón dispersas sobre la lámina foliar.",
                "measures": [
                    "Aplicar Propiconazole 25% EC (1 ml/L) o Tebuconazole (1.5 ml/L).",
                    "Evitar aplicaciones excesivas de nitrógeno.",
                    "Programar el riego temprano en la mañana para secar rápido el follaje."
                ],
            },
        },
    },
    "yellow_mosaic": {
        "scientific_name": "Begomovirus (Yellow Mosaic Virus)",
        "severity": "critical",
        "translations": {
            "en": {
                "disease": "Yellow Mosaic Virus & Chlorosis (YMV)",
                "diagnosis": "Deep Vision CNN detects **Yellow Mosaic Virus (YMV)** / acute chlorosis evidenced by irregular bright yellow mottling and interveinal chlorophyll loss.",
                "measures": [
                    "Control whitefly vectors using Acetamiprid 20% SP (0.4 g/L) or Imidacloprid 17.8% SL (0.5 ml/L).",
                    "Install 10-12 yellow sticky traps per acre to trap migrating whiteflies.",
                    "Apply foliar NPK 19:19:19 (5 g/L) + micronutrient chelate to support recovery."
                ],
            },
            "hi": {
                "disease": "येलो मोज़ेक वायरस (पीला मोज़ेक रोग)",
                "diagnosis": "डीप विज़न CNN ने **येलो मोज़ेक वायरस (YMV)** की पहचान की है, जिसमें पत्तियों पर पीले-हरे चकत्ते और क्लोरोफिल की कमी दिखती है।",
                "measures": [
                    "सफेद मक्खी की रोकथाम के लिए एसिटामिप्रिड 20% SP (0.4 ग्राम/लीटर) या इमिडाक्लोप्रिड (0.5 मिली/लीटर) छिड़कें।",
                    "प्रति एकड़ 10-12 पीले चिपचिपे ट्रैप (Yellow Sticky Traps) लगाएं।",
                    "फसल को ताकत देने के लिए NPK 19:19:19 (5 ग्राम/लीटर) का छिड़काव करें।"
                ],
            },
            "mr": {
                "disease": "येलो मोझॅक व्हायरस (पिवळा मोझॅक रोग)",
                "diagnosis": "डीप व्हिजन CNN ने **येलो मोझॅक व्हायरस (YMV)** ओळखला आहे, ज्यामध्ये पानांवर पिवळे चट्टे आणि हरितद्रव्याची कमतरता दिसते.",
                "measures": [
                    "पांढऱ्या माशीच्या नियंत्रणासाठी असिटामिप्रीड 20% SP (0.4 ग्रॅम/लिटर) किंवा इमिडाक्लोप्रिड (0.5 मिली/लिटर) फवारा.",
                    "शेतात एकरी 10 ते 12 पिवळे चिकट सापळे लावा.",
                    "पानांच्या वाढीसाठी विद्राव्य NPK 19:19:19 (5 ग्रॅम/लिटर) फवारणी करा."
                ],
            },
            "es": {
                "disease": "Virus del Mosaico Amarillo (YMV)",
                "diagnosis": "La red CNN detecta **Virus del Mosaico Amarillo (YMV)** con moteado amarillo irregular y pérdida de clorofila.",
                "measures": [
                    "Controlar la mosca blanca con Acetamiprid 20% SP (0.4 g/L) o Imidacloprid (0.5 ml/L).",
                    "Instalar 10-12 trampas pegajosas amarillas por acre.",
                    "Aplicar fertilizante foliar NPK 19:19:19 (5 g/L)."
                ],
            },
        },
    },
    "powdery_mildew": {
        "scientific_name": "Erysiphe / Leveillula taurica",
        "severity": "moderate",
        "translations": {
            "en": {
                "disease": "Powdery Mildew Fungal Infection",
                "diagnosis": "Deep Vision CNN detects **Powdery Mildew** characterized by white talcum-like mycelial patches and dusty spore colonies across the leaf surface.",
                "measures": [
                    "Spray Wettable Sulfur 80% WP (2.5 g/L) or Hexaconazole 5% EC (1 ml/L).",
                    "Use organic Neem Oil (5 ml/L) with potassium bicarbonate in early stages.",
                    "Improve air circulation by avoiding overly dense planting and excess shade."
                ],
            },
            "hi": {
                "disease": "सफेद भुरी / चूर्णिल आसिता (Powdery Mildew)",
                "diagnosis": "डीप विज़न CNN ने **पाउडरी मिल्ड्यू (सफेद भुरी रोग)** की पहचान की है, जिसमें पत्तियों पर सफेद पाउडर जैसी फफूंद की परत दिखती है।",
                "measures": [
                    "घुलनशील सल्फर 80% WP (2.5 ग्राम/लीटर) या हेक्साकोनाज़ोल 5% EC (1 मिली/लीटर) का छिड़काव करें।",
                    "शुरुआती अवस्था में नीम का तेल (5 मिली/लीटर) का उपयोग करें।",
                    "खेत में हवा का प्रवाह सुधारें और अनावश्यक घनापन कम करें।"
                ],
            },
            "mr": {
                "disease": "पांढरी भुरी रोग (Powdery Mildew)",
                "diagnosis": "डीप व्हिजन CNN ने **पांढरी भुरी बुरशी (Powdery Mildew)** ओळखली आहे, ज्यामध्ये पानांवर पांढऱ्या पिठासारखा थर दिसतो.",
                "measures": [
                    "पाण्यात विरघळणारे गंधक 80% WP (2.5 ग्रॅम/लिटर) किंवा हेक्झाकोनाझोल 5% EC (1 मिली/लिटर) फवारा.",
                    "सुरुवातीच्या टप्प्यात निंबोळी तेल (5 मिली/लिटर) वापरू शकता.",
                    "पिकात हवा खेळती राहील याची काळजी घ्या."
                ],
            },
            "es": {
                "disease": "Oídio / Cenicilla Polvorienta",
                "diagnosis": "La red CNN detecta **Oídio (Powdery Mildew)** con manchas blancas polvorientas de micelio en la superficie foliar.",
                "measures": [
                    "Aplicar Azufre Mojable 80% WP (2.5 g/L) o Hexaconazol 5% EC (1 ml/L).",
                    "Usar aceite de neem orgánico (5 ml/L) en etapas tempranas.",
                    "Mejorar la ventilación del cultivo."
                ],
            },
        },
    },
    "leaf_curl_pest": {
        "scientific_name": "Thrips / Whitefly Leaf Curl & Foliar Pests",
        "severity": "high",
        "translations": {
            "en": {
                "disease": "Leaf Curl Complex & Foliar Pest Damage",
                "diagnosis": "Deep Vision CNN detects **Leaf Curl & Foliar Pest Damage** showing distorted margins, thickened veins, and irregular necrotic feeding lesions.",
                "measures": [
                    "Apply Spinosad 45% SC (0.3 ml/L) or Emamectin Benzoate 5% SG (0.4 g/L) for chewing/sucking pests.",
                    "Spray Neem Seed Kernel Extract (NSKE 5%) in the evening for eco-friendly pest deterrence.",
                    "Install pheromone traps (5/acre) to monitor and reduce moth/caterpillar populations."
                ],
            },
            "hi": {
                "disease": "पत्ती मरोड़िया व कीट प्रकोप (Leaf Curl & Pest)",
                "diagnosis": "डीप विज़न CNN ने **पत्ती मरोड़िया और कीट प्रकोप** की पहचान की है, जिसमें पत्तियों का मुड़ना, नसों का मोटा होना और कीड़ों के छेद दिखते हैं।",
                "measures": [
                    "इल्ली और रस चूसक कीटों के लिए स्पिनोसैड 45% SC (0.3 मिली/लीटर) या इमामेक्टिन बेंजोएट (0.4 ग्राम/लीटर) छिड़कें।",
                    "शाम के समय जैविक नीम अर्क (NSKE 5%) का छिड़काव करें।",
                    "कीट निगरानी के लिए प्रति एकड़ 5 फेरोमोन ट्रैप लगाएं।"
                ],
            },
            "mr": {
                "disease": "चुरडा-मुरडा व अळी कीड प्रादुर्भाव (Leaf Curl & Pest)",
                "diagnosis": "डीप व्हिजन CNN ने **चुरडा-मुरडा आणि अळी/कीड प्रादुर्भाव** ओळखला आहे, ज्यामध्ये पाने आकसलेली आणि कीटकांनी खाल्लेली दिसतात.",
                "measures": [
                    "अळी व रस शोषणाऱ्या किडींसाठी स्पिनोसॅड 45% SC (0.3 मिली/लिटर) किंवा इमामेक्टिन बेंझोएट (0.4 ग्रॅम/लिटर) फवारा.",
                    "संध्याकाळी 5% निंबोळी अर्काची फवारणी करा.",
                    "कीड नियंत्रणासाठी एकरी 5 कामगंध सापळे (Pheromone Traps) लावा."
                ],
            },
            "es": {
                "disease": "Rizado Foliar y Daño por Plagas",
                "diagnosis": "La red CNN detecta **Rizado Foliar y Daño por Plagas** con bordes deformados y perforaciones necróticas.",
                "measures": [
                    "Aplicar Spinosad 45% SC (0.3 ml/L) o Benzoato de Emamectina (0.4 g/L).",
                    "Rociar extracto de neem (5%) al atardecer.",
                    "Instalar trampas de feromonas (5 por acre)."
                ],
            },
        },
    },
}

SYMPTOM_KEYWORDS: List[Tuple[str, List[str]]] = [
    ("yellow_mosaic", ["yellow", "mosaic", "chlorosis", "पीले", "मोज़ेक", "पिवळे", "मोझॅक", "amarillo", "nitrogen"]),
    ("leaf_rust", ["rust", "orange", "pustule", "तांबेरा", "रस्ट", "तांबूस", "roya"]),
    ("early_blight", ["blight", "concentric", "target", "ring", "करपा", "झुलसा", "tizón", "brown spot", "black spot"]),
    ("powdery_mildew", ["powdery", "mildew", "white", "talcum", "सफेद", "भुरी", "पांढरी", "oídio", "cenicilla"]),
    ("leaf_curl_pest", ["curl", "hole", "caterpillar", "armyworm", "chew", "whitefly", "मरोड़िया", "छेद", "अळी", "चुरमुरणे", "rizado", "plaga"]),
    ("healthy", ["healthy", "normal", "green", "no spot", "स्वस्थ", "निरोगी", "sano"]),
]


def infer_class_from_symptoms(symptoms: str) -> str:
    """Deterministic keyword classifier used when only text symptoms are supplied."""
    msg = (symptoms or "").lower()
    for label, keywords in SYMPTOM_KEYWORDS:
        if any(k in msg for k in keywords):
            return label
    return "early_blight"


def get_multilingual_diagnosis(disease_key: str, language: str = "en") -> Dict:
    """Return localized disease label, diagnosis summary, and preventive measures."""
    entry = PATHOLOGY_KB.get(disease_key, PATHOLOGY_KB["early_blight"])
    lang = language if language in entry["translations"] else "en"
    tr = entry["translations"][lang]
    return {
        "disease_key": disease_key,
        "scientific_name": entry["scientific_name"],
        "severity": entry["severity"],
        "disease": tr["disease"],
        "diagnosis": tr["diagnosis"],
        "preventive_measures": tr["measures"],
    }
