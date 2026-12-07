# Demo Photo Attribution

## Close-Up Leaf Photos (`leaf_*.jpg`)

All 14 close-up leaf photos (`leaf_*.jpg`) are sourced from the **PlantVillage Dataset** (`raw/color/`):

- **Repository:** <https://github.com/spMohanty/PlantVillage-Dataset>
- **Authors:** David P. Hughes and Marcel Salathé
- **Paper:** *An open access repository of images on plant health to enable the development of mobile disease diagnostics* (arXiv:1511.08060, 2015)
- **License:** CC0 1.0 Universal (Public Domain Dedication)
- **Processing:** Converted to RGB, resized so the longest side is 640 px (`640×640`), and saved as JPEG (quality 82) for offline demo use in the mobile app and tarlAI Studio.

| File | Crop | PlantVillage Class | Original Source File (`raw/color/<class>/`) |
| --- | --- | --- | --- |
| `leaf_tomato_healthy_1.jpg` | Tomato | `Tomato___healthy` | `000146ff-92a4-4db6-90ad-8fce2ae4fddd___GH_HL Leaf 259.1.JPG` |
| `leaf_tomato_healthy_2.jpg` | Tomato | `Tomato___healthy` | `0184dc6b-bfc1-4515-ac59-bbadaf524e1a___GH_HL Leaf 422.1.JPG` |
| `leaf_tomato_early_blight.jpg` | Tomato | `Tomato___Early_blight` | `00e7c4b2-3005-4558-9cfa-235e356cb7a8___RS_Erly.B 7844.JPG` |
| `leaf_tomato_late_blight.jpg` | Tomato | `Tomato___Late_blight` | `005a2c1f-4e15-49e4-9e5c-61dc3ecf9708___RS_Late.B 5096.JPG` |
| `leaf_tomato_septoria.jpg` | Tomato | `Tomato___Septoria_leaf_spot` | `002533c1-722b-44e5-9d2e-91f7747b2543___Keller.St_CG 1831.JPG` |
| `leaf_tomato_yellow_curl.jpg` | Tomato | `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | `003bce78-28c9-4612-b148-f621e9a23bd4___YLCV_GCREC 5154.JPG` |
| `leaf_pepper_healthy_1.jpg` | Bell Pepper | `Pepper,_bell___healthy` | `0119205b-cfac-4322-be37-dcc401fcfa11___JR_HL 8527.JPG` |
| `leaf_pepper_healthy_2.jpg` | Bell Pepper | `Pepper,_bell___healthy` | `016ed5ad-be29-4e9d-8ae5-069a016b1327___JR_HL 8536.JPG` |
| `leaf_pepper_bacterial_spot.jpg` | Bell Pepper | `Pepper,_bell___Bacterial_spot` | `00f2e69a-1e56-412d-8a79-fdce794a17e4___JR_B.Spot 3132.JPG` |
| `leaf_potato_healthy.jpg` | Potato | `Potato___healthy` | `111cd9d8-4d27-4225-be9e-d29b21cf56b9___RS_HL 5419.JPG` |
| `leaf_potato_early_blight.jpg` | Potato | `Potato___Early_blight` | `001187a0-57ab-4329-baff-e7246a9edeb0___RS_Early.B 8178.JPG` |
| `leaf_corn_healthy.jpg` | Corn (Maize) | `Corn_(maize)___healthy` | `028ed539-32f5-4540-a6af-466179837de9___R.S_HL 8212 copy.jpg` |
| `leaf_corn_common_rust.jpg` | Corn (Maize) | `Corn_(maize)___Common_rust_` | `RS_Rust 1567.JPG` |
| `leaf_corn_blight.jpg` | Corn (Maize) | `Corn_(maize)___Northern_Leaf_Blight` | `011b766d-7744-420d-a1a1-57bdff9b4ddd___RS_NLB 4128.JPG` |

## Wide Field & Overview Stock Photos

The existing wide-angle stock photos (`corn.jpg`, `hand.jpg`, `hills.jpg`, `pots.jpg`, `rows.jpg`, `trays.jpg`) are retained in this directory for live camera preview backgrounds and backwards compatibility with earlier demo sessions.
