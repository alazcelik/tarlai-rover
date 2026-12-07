"""
The list of things the leaf model can recognise (tarlai-leaf-v1).

One entry per class. The ORDER of this list is the order of the model's outputs,
so never reorder it without retraining.

  key        short id used by the app and the desktop program
  crop, name what we show ("Tomato" / "Early blight")
  tr         Turkish name
  healthy    True for the "healthy leaf" classes
  advice     one or two short sentences of what to do (English and Turkish)
  pv         folder name in the PlantVillage dataset (lab photos)
  pd         folder names in the PlantDoc dataset (field photos), may be empty
"""

CLASSES = [
    # ---------------------------------------------------------------- tomato (main crop)
    dict(key="tomato_healthy", crop="Tomato", name="Healthy", tr="Sağlıklı", healthy=True,
         advice="Leaf looks healthy. Keep watering at the roots and check again next week.",
         advice_tr="Yaprak sağlıklı görünüyor. Kökten sulamaya devam et, haftaya tekrar bak.",
         pv="Tomato___healthy", pd=["Tomato leaf"]),
    dict(key="tomato_early_blight", crop="Tomato", name="Early blight", tr="Erken yanıklık", healthy=False,
         advice="Brown rings on older leaves. Remove the spotted leaves, water the soil not the leaves, mulch.",
         advice_tr="Yaşlı yapraklarda kahverengi halkalar. Lekeli yaprakları kopar, yaprağı değil toprağı sula, malçla.",
         pv="Tomato___Early_blight", pd=["Tomato Early blight leaf"]),
    dict(key="tomato_late_blight", crop="Tomato", name="Late blight", tr="Geç yanıklık (mildiyö)", healthy=False,
         advice="Spreads fast in cool, wet weather. Remove sick plants quickly and ask an agronomist about a spray.",
         advice_tr="Serin ve nemli havada hızla yayılır. Hasta bitkileri hemen sök, ilaç için bir ziraat mühendisine danış.",
         pv="Tomato___Late_blight", pd=["Tomato leaf late blight"]),
    dict(key="tomato_leaf_mold", crop="Tomato", name="Leaf mold", tr="Yaprak küfü", healthy=False,
         advice="Likes humid air. Give plants more space and air, remove the worst leaves.",
         advice_tr="Nemli havayı sever. Bitkiler arasını aç, havalandır, en kötü yaprakları kopar.",
         pv="Tomato___Leaf_Mold", pd=["Tomato mold leaf"]),
    dict(key="tomato_septoria", crop="Tomato", name="Septoria leaf spot", tr="Septorya yaprak lekesi", healthy=False,
         advice="Many small spots with dark edges. Remove lower leaves, avoid wetting the leaves.",
         advice_tr="Kenarı koyu çok sayıda küçük leke. Alt yaprakları kopar, yaprakları ıslatma.",
         pv="Tomato___Septoria_leaf_spot", pd=["Tomato Septoria leaf spot"]),
    dict(key="tomato_bacterial_spot", crop="Tomato", name="Bacterial spot", tr="Bakteriyel leke", healthy=False,
         advice="Spread by water splashes. Do not work with wet plants, remove spotted leaves.",
         advice_tr="Su sıçramasıyla yayılır. Bitkiler ıslakken çalışma, lekeli yaprakları kopar.",
         pv="Tomato___Bacterial_spot", pd=["Tomato leaf bacterial spot"]),
    dict(key="tomato_yellow_leaf_curl", crop="Tomato", name="Yellow leaf curl virus", tr="Sarı yaprak kıvırcıklığı virüsü", healthy=False,
         advice="Carried by whiteflies. Pull out sick plants, control whiteflies (yellow sticky traps).",
         advice_tr="Beyaz sinekle taşınır. Hasta bitkileri sök, beyaz sineği kontrol et (sarı yapışkan tuzak).",
         pv="Tomato___Tomato_Yellow_Leaf_Curl_Virus", pd=["Tomato leaf yellow virus"]),
    dict(key="tomato_mosaic", crop="Tomato", name="Mosaic virus", tr="Mozaik virüsü", healthy=False,
         advice="No cure. Remove sick plants and wash hands and tools before touching healthy ones.",
         advice_tr="Tedavisi yok. Hasta bitkileri sök, sağlamlara dokunmadan önce elini ve aletleri yıka.",
         pv="Tomato___Tomato_mosaic_virus", pd=["Tomato leaf mosaic virus"]),
    # ---------------------------------------------------------------- pepper
    dict(key="pepper_healthy", crop="Pepper", name="Healthy", tr="Sağlıklı", healthy=True,
         advice="Leaf looks healthy. Keep watering at the roots and check again next week.",
         advice_tr="Yaprak sağlıklı görünüyor. Kökten sulamaya devam et, haftaya tekrar bak.",
         pv="Pepper,_bell___healthy", pd=["Bell_pepper leaf"]),
    dict(key="pepper_bacterial_spot", crop="Pepper", name="Bacterial spot", tr="Bakteriyel leke", healthy=False,
         advice="Spread by water splashes. Remove spotted leaves, water at the roots, rotate crops next year.",
         advice_tr="Su sıçramasıyla yayılır. Lekeli yaprakları kopar, kökten sula, seneye ekim yerini değiştir.",
         pv="Pepper,_bell___Bacterial_spot", pd=["Bell_pepper leaf spot"]),
    # ---------------------------------------------------------------- potato
    dict(key="potato_healthy", crop="Potato", name="Healthy", tr="Sağlıklı", healthy=True,
         advice="Leaf looks healthy. Keep checking, especially after rain.",
         advice_tr="Yaprak sağlıklı görünüyor. Özellikle yağmurdan sonra kontrol etmeye devam et.",
         pv="Potato___healthy", pd=[]),
    dict(key="potato_early_blight", crop="Potato", name="Early blight", tr="Erken yanıklık", healthy=False,
         advice="Brown rings on older leaves. Remove spotted leaves and keep plants well fed.",
         advice_tr="Yaşlı yapraklarda kahverengi halkalar. Lekeli yaprakları kopar, bitkiyi iyi besle.",
         pv="Potato___Early_blight", pd=["Potato leaf early blight"]),
    dict(key="potato_late_blight", crop="Potato", name="Late blight", tr="Geç yanıklık (mildiyö)", healthy=False,
         advice="Spreads fast in cool, wet weather. Act quickly: remove sick plants, ask an agronomist.",
         advice_tr="Serin ve nemli havada hızla yayılır. Çabuk davran: hasta bitkileri sök, ziraat mühendisine danış.",
         pv="Potato___Late_blight", pd=["Potato leaf late blight"]),
    # ---------------------------------------------------------------- corn (maize)
    dict(key="corn_healthy", crop="Corn", name="Healthy", tr="Sağlıklı", healthy=True,
         advice="Leaf looks healthy. Keep checking every week.",
         advice_tr="Yaprak sağlıklı görünüyor. Her hafta kontrol etmeye devam et.",
         pv="Corn_(maize)___healthy", pd=[]),
    dict(key="corn_common_rust", crop="Corn", name="Common rust", tr="Pas hastalığı", healthy=False,
         advice="Small rust-brown bumps. Usually mild; watch it, and choose resistant seed next year.",
         advice_tr="Küçük pas renkli kabarcıklar. Genelde hafiftir; takip et, seneye dayanıklı tohum seç.",
         pv="Corn_(maize)___Common_rust_", pd=["Corn rust leaf"]),
    dict(key="corn_northern_leaf_blight", crop="Corn", name="Northern leaf blight", tr="Kuzey yaprak yanıklığı", healthy=False,
         advice="Long grey-brown streaks. Remove crop leftovers after harvest, rotate crops.",
         advice_tr="Uzun gri-kahve çizgiler. Hasattan sonra artıkları temizle, ekim nöbeti uygula.",
         pv="Corn_(maize)___Northern_Leaf_Blight", pd=["Corn leaf blight"]),
    dict(key="corn_gray_leaf_spot", crop="Corn", name="Gray leaf spot", tr="Gri yaprak lekesi", healthy=False,
         advice="Grey rectangular spots, likes humid weather. Rotate crops, remove leftovers.",
         advice_tr="Gri dikdörtgen lekeler, nemli havayı sever. Ekim nöbeti uygula, artıkları temizle.",
         pv="Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot", pd=["Corn Gray leaf spot"]),
]

KEYS = [c["key"] for c in CLASSES]

# Model input: images are resized so the short side is SIZE, then the centre SIZE x SIZE square is cut out.
SIZE = 224
MEAN = [0.485, 0.456, 0.406]   # ImageNet numbers, because the model started from ImageNet weights
STD = [0.229, 0.224, 0.225]
