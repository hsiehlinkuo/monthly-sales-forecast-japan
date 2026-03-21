from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder
import torch
from torchvision import models, transforms

from api.logger import log_info

from ..models.store import SimilarStore
from .faiss_components.candidates import candidate_rows_for_location


NUMERIC_COLUMNS = [
    "population",
    "lat",
    "lon",
    "店舗間口幅",
    "店頭売り場面積",
    "建物面積１Ｆ",
    "家賃（税抜）",
    "宅配時長",
    "営業時長",
    "その他",
    "スポーツ・レジャー",
    "医療・福祉",
    "娯楽・サービス",
    "宗教・葬祭",
    "宿泊・観光業",
    "小売・販売業",
    "工芸・美術",
    "建設・建築業",
    "情報通信・IT",
    "教育・文化・研究",
    "環境・エネルギー",
    "美容・ファッション",
    "行政・公共機関",
    "製造・加工業",
    "農林水産業",
    "運輸・物流業",
    "金融・保険・不動産",
    "飲食・外食業",
]
EMBEDDING_COLUMNS = [f"emb_{i}" for i in range(32)]
CATEGORICAL_COLUMNS = [
    "ランドリー併設",
    "複合施設",
    "店舗立地",
    "店舗タイプ",
    "駐車場有無",
    "ホットショーケース",
]
LOCATION_LABEL_TO_CODE = {"オフイス": 0, "住宅": 1, "商店街": 2, "郊外": 3, "駅前": 4}
LOCATION_CODE_TO_LABEL = {value: key for key, value in LOCATION_LABEL_TO_CODE.items()}
STORE_TYPE_LABEL_TO_CODE = {"ビルイン": 0, "ロードサイド": 1}
STORE_TYPE_CODE_TO_LABEL = {value: key for key, value in STORE_TYPE_LABEL_TO_CODE.items()}
PARKING_LABEL_TO_CODE = {"有": 0, "無": 1}
LAUNDRY_LABEL_TO_CODE = {"有": 0, "無": 1, "理容店学生服": 2}
HOT_SHOWCASE_LABEL_TO_CODE = {"0": 2, "1": 0, "2": 1}
NO_COMPLEX_CODE = 142
DETAIL_POI_COLUMNS = [
    "その他",
    "スポーツ・レジャー",
    "医療・福祉",
    "娯楽・サービス",
    "宗教・葬祭",
    "宿泊・観光業",
    "小売・販売業",
    "工芸・美術",
    "建設・建築業",
    "情報通信・IT",
    "教育・文化・研究",
    "環境・エネルギー",
    "美容・ファッション",
    "行政・公共機関",
    "製造・加工業",
    "農林水産業",
    "運輸・物流業",
    "金融・保険・不動産",
    "飲食・外食業",
]
DEFAULT_SOURCE_CSV_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "task2" / "df_final_with_variance_fixed_noemb.csv"
)
DEFAULT_IMAGE_DIR_PATH = Path(__file__).resolve().parents[2] / "data" / "task2" / "map"

@dataclass
class QueryStoreContext:
    store_id: str
    image_path: str
    image_feature_512: np.ndarray
    selection_row: Dict[str, Any]


@dataclass
class SimilarStoreSelectionResult:
    similar_stores: List[SimilarStore]
    target_prediction: float
    target_json_path: str
    similar_json_path: str


class _CompatIndex:
    def __init__(self, ntotal: int):
        self.ntotal = int(ntotal)


class FAISSVectorService:
    """兼容保留的店铺筛选服务。

    外部仍沿用历史 `FAISSVectorService` 名称与 `get_candidate_stores` 接口，
    内部实现已替换为工程师提供的:
    Carto图像 -> ResNet18特征 -> PCA32 -> RandomForest proximity 相似店筛选。
    """

    def __init__(
        self,
        metadata_path: str = "vector_db/store_metadata.csv",
        source_csv_path: Optional[str] = None,
        image_dir: Optional[str] = None,
    ):
        self.metadata_path = Path(metadata_path)
        self.source_csv_path = self._resolve_source_csv_path(source_csv_path)
        self.image_dir = self._resolve_image_dir(image_dir)

        self.index: Optional[_CompatIndex] = None
        self.metadata: Optional[pd.DataFrame] = None
        self.source_df: Optional[pd.DataFrame] = None
        self._store_name_lookup: Dict[str, str] = {}

        self._feature_model = None
        self._feature_transform = None
        self._base_features_512: Optional[np.ndarray] = None
        self._base_valid_mask: Optional[np.ndarray] = None
        self._non_default_complex_codes: Optional[List[int]] = None

        if self.source_csv_path.exists():
            self.load_index()

    @staticmethod
    def _first_existing_path(candidates: List[str], kind: str) -> Path:
        for candidate in candidates:
            if not candidate:
                continue
            path = Path(candidate)
            if path.exists():
                return path
        if candidates and candidates[0]:
            return Path(candidates[0])
        raise ValueError(f"未配置可用的{kind}路径")

    def _resolve_source_csv_path(self, source_csv_path: Optional[str]) -> Path:
        if source_csv_path:
            return Path(source_csv_path)
        return self._first_existing_path(
            [
                os.getenv("TASK2_RF_SOURCE_CSV", "").strip(),
                str(DEFAULT_SOURCE_CSV_PATH),
                "/Users/xiepingguo/Desktop/20260319新材料/df_final_with_variance_fixed_noemb.csv",
            ],
            "任务2筛选CSV",
        )

    def _resolve_image_dir(self, image_dir: Optional[str]) -> Path:
        if image_dir:
            return Path(image_dir)
        return self._first_existing_path(
            [
                os.getenv("TASK2_RF_IMAGE_DIR", "").strip(),
                str(DEFAULT_IMAGE_DIR_PATH),
                "/Users/xiepingguo/Desktop/20260319新材料/map",
                "data/raw/satellite",
            ],
            "任务2筛选图像目录",
        )

    @staticmethod
    def _normalize_store_id(value: Any) -> str:
        if value is None:
            return ""
        try:
            if pd.isna(value):
                return ""
        except Exception:
            pass
        text = str(value).strip()
        if not text:
            return ""
        try:
            return str(int(float(text)))
        except Exception:
            return text

    @staticmethod
    def _safe_float(value: Any, default: float = 0.0) -> float:
        try:
            if value is None or pd.isna(value):
                return default
            return float(value)
        except Exception:
            return default

    @staticmethod
    def _to_native(value: Any):
        if pd.isna(value):
            return None
        if isinstance(value, (np.integer,)):
            return int(value)
        if isinstance(value, (np.floating,)):
            return float(value)
        if isinstance(value, (np.bool_,)):
            return bool(value)
        return value

    def load_index(self):
        self._ensure_source_loaded()

    def _ensure_source_loaded(self):
        if self.source_df is not None and self.metadata is not None and self.index is not None:
            return
        if not self.source_csv_path.exists():
            raise ValueError(f"任务2筛选CSV不存在: {self.source_csv_path}")

        self.source_df = pd.read_csv(self.source_csv_path).copy()
        if "store_id" not in self.source_df.columns:
            raise ValueError(f"筛选CSV缺少 store_id 列: {self.source_csv_path}")

        self.source_df["store_id"] = self.source_df["store_id"].map(self._normalize_store_id)
        self._store_name_lookup = self._load_store_name_lookup()
        self.metadata = self._build_reference_metadata(self.source_df)
        self.index = _CompatIndex(len(self.metadata))

    def _load_store_name_lookup(self) -> Dict[str, str]:
        if not self.metadata_path.exists():
            return {}
        try:
            metadata = pd.read_csv(self.metadata_path, usecols=["store_id", "store_name"])
        except Exception:
            return {}
        lookup: Dict[str, str] = {}
        for _, row in metadata.iterrows():
            sid = self._normalize_store_id(row.get("store_id"))
            if sid:
                lookup[sid] = str(row.get("store_name", sid))
        return lookup

    def _build_reference_metadata(self, df: pd.DataFrame) -> pd.DataFrame:
        rows: List[Dict[str, Any]] = []
        for _, row in df.iterrows():
            sid = self._normalize_store_id(row.get("store_id"))
            poi_groups = self._aggregate_grouped_poi_counts(row)
            rows.append(
                {
                    "store_id": sid,
                    "store_name": self._store_name_lookup.get(sid, sid),
                    "avg_sales": self._safe_float(row.get("平均销售额"), 0.0),
                    "satellite_image_path": str(self.image_dir / f"{sid}.png"),
                    "store_location": self._decode_store_location(row.get("店舗立地")),
                    "store_type": self._decode_store_type(row.get("店舗タイプ")),
                    "complex_facilities": self._decode_complex_facilities(row.get("複合施設")),
                    "parking": self._decode_parking(row.get("駐車場有無")),
                    "storefront_area": self._safe_float(row.get("店頭売り場面積"), 0.0),
                    "rent": self._safe_float(row.get("家賃（税抜）"), 0.0),
                    "population": int(self._safe_float(row.get("population"), 0.0)),
                    "poi_office": int(poi_groups["office"]),
                    "poi_industrial": int(poi_groups["industrial_logistics"]),
                    "poi_education": int(poi_groups["education_culture"]),
                    "poi_retail": int(poi_groups["retail_dining"]),
                    "poi_tourism": int(poi_groups["tourism"]),
                    "latitude": self._safe_float(row.get("lat"), 0.0),
                    "longitude": self._safe_float(row.get("lon"), 0.0),
                }
            )
        metadata = pd.DataFrame(rows)
        if "store_id" in metadata.columns:
            metadata = metadata.sort_values(by="store_id").reset_index(drop=True)
        return metadata

    @staticmethod
    def _decode_store_location(value: Any) -> str:
        try:
            code = int(float(value))
        except Exception:
            return "unknown"
        return LOCATION_CODE_TO_LABEL.get(code, "unknown")

    @staticmethod
    def _decode_store_type(value: Any) -> str:
        try:
            code = int(float(value))
        except Exception:
            return "unknown"
        return STORE_TYPE_CODE_TO_LABEL.get(code, "unknown")

    @staticmethod
    def _decode_complex_facilities(value: Any) -> str:
        try:
            code = int(float(value))
        except Exception:
            return "No"
        return "No" if code == NO_COMPLEX_CODE else "Yes"

    @staticmethod
    def _decode_parking(value: Any) -> str:
        try:
            code = int(float(value))
        except Exception:
            return "No"
        return "Yes" if code == 0 else "No"

    def _aggregate_grouped_poi_counts(self, row: pd.Series) -> Dict[str, float]:
        get = lambda column: self._safe_float(row.get(column), 0.0)
        return {
            "office": get("その他") + get("情報通信・IT") + get("金融・保険・不動産") + get("行政・公共機関"),
            "industrial_logistics": get("建設・建築業") + get("製造・加工業") + get("農林水産業") + get("運輸・物流業") + get("環境・エネルギー"),
            "education_culture": get("教育・文化・研究") + get("工芸・美術") + get("医療・福祉"),
            "retail_dining": get("小売・販売業") + get("飲食・外食業") + get("美容・ファッション"),
            "tourism": get("宿泊・観光業") + get("娯楽・サービス") + get("スポーツ・レジャー") + get("宗教・葬祭"),
        }

    def _ensure_feature_model(self):
        if self._feature_model is not None and self._feature_transform is not None:
            return
        backbone = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
        backbone.fc = torch.nn.Identity()
        backbone.eval()
        self._feature_model = backbone
        self._feature_transform = transforms.Compose(
            [
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406],
                    std=[0.229, 0.224, 0.225],
                ),
            ]
        )

    def _compute_image_feature(self, image_path: str) -> np.ndarray:
        self._ensure_feature_model()
        with Image.open(image_path) as image:
            image = image.convert("RGB")
        tensor = self._feature_transform(image).unsqueeze(0)
        with torch.inference_mode():
            feature = self._feature_model(tensor).detach().cpu().numpy().reshape(-1)
        return feature.astype(np.float32, copy=False)

    def _ensure_feature_cache(self):
        self._ensure_source_loaded()
        if self._base_features_512 is not None and self._base_valid_mask is not None:
            return

        features: List[np.ndarray] = []
        valid_mask: List[bool] = []
        assert self.source_df is not None
        for _, row in self.source_df.iterrows():
            sid = self._normalize_store_id(row.get("store_id"))
            image_path = self.image_dir / f"{sid}.png"
            if not image_path.exists():
                features.append(np.full(512, np.nan, dtype=np.float32))
                valid_mask.append(False)
                continue
            try:
                features.append(self._compute_image_feature(str(image_path)))
                valid_mask.append(True)
            except Exception:
                features.append(np.full(512, np.nan, dtype=np.float32))
                valid_mask.append(False)

        self._base_features_512 = np.vstack(features).astype(np.float32)
        self._base_valid_mask = np.array(valid_mask, dtype=bool)

    def _complex_facility_code(self, label: Any, store_id: str) -> Optional[int]:
        if label is None or label == "":
            return None
        normalized = str(label).strip()
        if normalized in {"無", "No", "no", "0"}:
            return NO_COMPLEX_CODE
        if normalized not in {"有", "Yes", "yes", "1"}:
            try:
                return int(float(normalized))
            except Exception:
                return None
        if self._non_default_complex_codes is None:
            assert self.source_df is not None
            codes = sorted(
                {
                    int(float(value))
                    for value in self.source_df["複合施設"].dropna().tolist()
                    if int(float(value)) != NO_COMPLEX_CODE
                }
            )
            self._non_default_complex_codes = codes or [149]
        digest = hashlib.sha256(store_id.encode("utf-8")).hexdigest()
        idx = int(digest[:8], 16) % len(self._non_default_complex_codes)
        return self._non_default_complex_codes[idx]

    @staticmethod
    def _maybe_code(value: Any, mapping: Dict[str, int]) -> Optional[int]:
        if value is None or value == "":
            return None
        text = str(value).strip()
        if text in mapping:
            return mapping[text]
        try:
            return int(float(text))
        except Exception:
            return None

    def _build_selection_row(self, request_data: dict, store_id: str) -> Dict[str, Any]:
        selection_inputs = dict(request_data.get("selection_inputs", {}))
        row: Dict[str, Any] = {
            "store_id": self._normalize_store_id(store_id),
            "population": self._safe_float(selection_inputs.get("population"), np.nan),
            "lat": self._safe_float(request_data.get("lat"), np.nan),
            "lon": self._safe_float(request_data.get("lon"), np.nan),
            "店舗間口幅": selection_inputs.get("店舗間口幅"),
            "ランドリー併設": self._maybe_code(selection_inputs.get("ランドリー併設"), LAUNDRY_LABEL_TO_CODE),
            "複合施設": self._complex_facility_code(selection_inputs.get("複合施設"), store_id),
            "店舗立地": self._maybe_code(selection_inputs.get("店舗立地"), LOCATION_LABEL_TO_CODE),
            "店舗タイプ": self._maybe_code(selection_inputs.get("店舗タイプ"), STORE_TYPE_LABEL_TO_CODE),
            "駐車場有無": self._maybe_code(selection_inputs.get("駐車場有無"), PARKING_LABEL_TO_CODE),
            "ホットショーケース": self._maybe_code(selection_inputs.get("ホットショーケース"), HOT_SHOWCASE_LABEL_TO_CODE),
            "店頭売り場面積": selection_inputs.get("店頭売り場面積"),
            "建物面積１Ｆ": selection_inputs.get("建物面積１Ｆ"),
            "家賃（税抜）": selection_inputs.get("家賃（税抜）"),
            "宅配時長": selection_inputs.get("宅配時長"),
            "営業時長": selection_inputs.get("営業時長"),
            "平均销售额": np.nan,
        }
        for column in DETAIL_POI_COLUMNS:
            row[column] = selection_inputs.get(column)
        return row

    def prepare_query_store(self, request_data: dict, store_id: str, image_path: str) -> QueryStoreContext:
        image_feature_512 = self._compute_image_feature(image_path)
        selection_row = self._build_selection_row(request_data, store_id)
        return QueryStoreContext(
            store_id=self._normalize_store_id(store_id),
            image_path=image_path,
            image_feature_512=image_feature_512,
            selection_row=selection_row,
        )

    def _extract_json_features(self, row: pd.Series) -> Dict[str, Any]:
        return {
            "crowd flow around the store": self._to_native(row.get("population")),
            "store location category": self._decode_store_location(row.get("店舗立地")),
            "store type / building form": self._decode_store_type(row.get("店舗タイプ")),
            "located in complex facility": self._decode_complex_facilities(row.get("複合施設")),
            "parking availability": self._decode_parking(row.get("駐車場有無")),
            "sales floor area": self._to_native(row.get("店頭売り場面積")),
            "rent before tax": self._to_native(row.get("家賃（税抜）")),
        }

    @staticmethod
    def _round_sales(value: Any) -> int:
        return int(round(float(value)))

    def _artifact_dir(self, store_id: str) -> Path:
        base = Path("results/task2_predictions") / "artifacts" / store_id
        base.mkdir(parents=True, exist_ok=True)
        return base

    def _build_similar_store(self, row: pd.Series, similarity_score: float, ml_reference_prediction: float) -> SimilarStore:
        sid = self._normalize_store_id(row.get("store_id"))
        metadata_row = None
        if self.metadata is not None:
            matches = self.metadata[self.metadata["store_id"] == sid]
            if not matches.empty:
                metadata_row = matches.iloc[0]

        poi_groups = self._aggregate_grouped_poi_counts(row)
        return SimilarStore(
            store_id=sid,
            store_name=str(metadata_row["store_name"]) if metadata_row is not None else self._store_name_lookup.get(sid, sid),
            similarity_score=float(similarity_score),
            avg_sales=self._safe_float(row.get("平均销售额"), 0.0),
            predicted_sales=None,
            ml_reference_prediction=float(ml_reference_prediction),
            satellite_image_path=str(self.image_dir / f"{sid}.png"),
            latitude=self._safe_float(row.get("lat"), 0.0),
            longitude=self._safe_float(row.get("lon"), 0.0),
            population=int(self._safe_float(row.get("population"), 0.0)),
            store_location=self._decode_store_location(row.get("店舗立地")),
            store_type=self._decode_store_type(row.get("店舗タイプ")),
            complex_facilities=self._decode_complex_facilities(row.get("複合施設")),
            parking=self._decode_parking(row.get("駐車場有無")),
            storefront_area=self._safe_float(row.get("店頭売り場面積"), 0.0),
            rent=self._safe_float(row.get("家賃（税抜）"), 0.0),
            poi_office=int(poi_groups["office"]),
            poi_industrial=int(poi_groups["industrial_logistics"]),
            poi_education=int(poi_groups["education_culture"]),
            poi_retail=int(poi_groups["retail_dining"]),
            poi_tourism=int(poi_groups["tourism"]),
        )

    def search_similar_stores(
        self,
        query_vector: QueryStoreContext,
        store_location: str = None,  # noqa: ARG002
        k: int = 5,
        query_context: Optional[dict] = None,  # noqa: ARG002
    ) -> SimilarStoreSelectionResult:
        """
        兼容保留历史方法名；现在输入为 QueryStoreContext，输出为RF相似店筛选结果。
        """
        if not isinstance(query_vector, QueryStoreContext):
            raise ValueError("search_similar_stores 现需传入 QueryStoreContext")

        self._ensure_source_loaded()
        self._ensure_feature_cache()
        assert self.source_df is not None
        assert self._base_features_512 is not None
        assert self._base_valid_mask is not None

        log_info("    → 组合基础门店与新店图像特征...")
        all_features_512 = np.vstack([self._base_features_512, query_vector.image_feature_512.reshape(1, -1)])
        all_valid_mask = np.concatenate([self._base_valid_mask, np.array([True], dtype=bool)])
        valid_features = all_features_512[all_valid_mask]
        if len(valid_features) < 32:
            raise ValueError(f"有效图像数量不足，无法执行PCA32: {len(valid_features)}")

        log_info("    → 执行PCA降维（512 -> 32）...")
        pca = PCA(n_components=32, random_state=42)
        valid_features_32 = pca.fit_transform(valid_features)
        features_32 = np.full((len(all_features_512), 32), np.nan, dtype=np.float32)
        features_32[all_valid_mask] = valid_features_32

        augmented_df = pd.concat(
            [
                self.source_df.reset_index(drop=True),
                pd.DataFrame([query_vector.selection_row]),
            ],
            ignore_index=True,
        )
        for idx, column in enumerate(EMBEDDING_COLUMNS):
            augmented_df[column] = features_32[:, idx]

        target_idx = len(augmented_df) - 1
        train_idx = np.array([idx for idx in augmented_df.index if idx != target_idx], dtype=int)

        train_df = augmented_df.loc[train_idx].copy()
        target_df = augmented_df.loc[[target_idx]].copy()

        train_num = train_df[NUMERIC_COLUMNS + EMBEDDING_COLUMNS].copy()
        medians = train_num.median(numeric_only=True)
        train_num = train_num.fillna(medians)
        target_num = target_df[NUMERIC_COLUMNS + EMBEDDING_COLUMNS].copy().fillna(medians)

        encoder = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
        train_cat = encoder.fit_transform(train_df[CATEGORICAL_COLUMNS].fillna("無し").astype(str))
        target_cat = encoder.transform(target_df[CATEGORICAL_COLUMNS].fillna("無し").astype(str))

        x_train = np.concatenate([train_num.to_numpy(), train_cat], axis=1)
        x_target = np.concatenate([target_num.to_numpy(), target_cat], axis=1)
        y_train = train_df["平均销售额"].fillna(0).to_numpy()

        log_info("    → 训练RandomForest并计算proximity相似度...")
        rf_sales = RandomForestRegressor(
            n_estimators=int(os.getenv("TASK2_RF_TREES", "300")),
            n_jobs=int(os.getenv("TASK2_RF_N_JOBS", "-1")),
            random_state=42,
        )
        rf_sales.fit(x_train, y_train)

        target_prediction = float(rf_sales.predict(x_target)[0])
        train_predictions = rf_sales.predict(x_train)
        true_sales_train = y_train.astype(float)
        signed_err_train = train_predictions - true_sales_train
        abs_err_train = np.abs(signed_err_train)
        err_pct_train = np.where(
            true_sales_train != 0,
            signed_err_train / true_sales_train * 100.0,
            np.nan,
        )

        leaves_train = rf_sales.apply(x_train)
        leaf_target = rf_sales.apply(x_target)[0]
        similarity = (leaves_train == leaf_target[None, :]).mean(axis=1)

        topk = min(10, len(train_idx))
        top_positions = np.argsort(-similarity)[:topk]
        top_train_row_idx = train_idx[top_positions]

        similar_stores: List[SimilarStore] = []
        similar_json_payload: List[Dict[str, Any]] = []
        for pos, row_idx in zip(top_positions, top_train_row_idx):
            row = augmented_df.loc[row_idx]
            similar_store = self._build_similar_store(
                row=row,
                similarity_score=float(similarity[pos]),
                ml_reference_prediction=float(train_predictions[pos]),
            )
            similar_stores.append(similar_store)
            similar_json_payload.append(
                {
                    "store_id": int(self._normalize_store_id(row.get("store_id"))),
                    "row_idx": int(row_idx),
                    "similarity": float(similarity[pos]),
                    "pred_sales": self._round_sales(train_predictions[pos]),
                    "true_sales": self._round_sales(true_sales_train[pos]),
                    "signed_error": self._round_sales(signed_err_train[pos]),
                    "abs_error": self._round_sales(abs_err_train[pos]),
                    "error_pct": None if np.isnan(err_pct_train[pos]) else round(float(err_pct_train[pos]), 2),
                    "features": self._extract_json_features(row),
                }
            )

        artifact_dir = self._artifact_dir(query_vector.store_id)
        target_json_path = artifact_dir / f"target_store_{query_vector.store_id}.json"
        similar_json_path = artifact_dir / f"similar_stores_{query_vector.store_id}.json"
        target_payload = {
            "target_store": {
                "store_id": self._normalize_store_id(query_vector.store_id),
                "row_idx": int(target_idx),
                "pred_sales": self._round_sales(target_prediction),
                "features": self._extract_json_features(augmented_df.loc[target_idx]),
            }
        }
        with open(target_json_path, "w", encoding="utf-8") as f:
            json.dump(target_payload, f, ensure_ascii=False, indent=2)
        with open(similar_json_path, "w", encoding="utf-8") as f:
            json.dump(similar_json_payload, f, ensure_ascii=False, indent=2)

        return SimilarStoreSelectionResult(
            similar_stores=similar_stores[:k],
            target_prediction=target_prediction,
            target_json_path=str(target_json_path),
            similar_json_path=str(similar_json_path),
        )

    def get_candidate_stores(self, store_location: str, limit: int = 200) -> List[Dict[str, Any]]:
        self._ensure_source_loaded()
        assert self.metadata is not None
        return candidate_rows_for_location(
            metadata=self.metadata,
            store_location=store_location,
            limit=limit,
        )
