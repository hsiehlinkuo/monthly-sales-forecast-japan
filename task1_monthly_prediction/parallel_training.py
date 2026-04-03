#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
任务1并行执行器

执行策略：
1. 训练阶段：月份数据加载并行 + 初始预测并行
2. 反思阶段：严格顺序执行（保持历史依赖）
3. 预测阶段：月份数据加载并行 + 初始预测并行 + 反思后预测并行

治理能力：
- run_id/结构化事件日志
- 阶段耗时与指标落盘
- checkpoint断点续跑
- 配置与代码版本快照
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import time
from typing import Dict, List, Optional, Tuple
try:
    from state import GraphState, create_initial_state
    from nodes import (
        check_and_prepare_data,
        prepare_data,
        load_month_data,
        predict_initial,
        predict_with_reflection,
        reflect_on_prediction,
        evaluate_results,
    )
    from utils.run_governance import RunGovernance
    from parallel_components import (
        apply_pipeline_inputs,
        build_parallel_run_params,
        build_predict_initial_item,
        calc_api_workers,
        extract_stage_metrics,
        filter_months_present,
        normalize_dict_result,
        order_results_by_month,
        pick_last_or_none,
    )
except ModuleNotFoundError:
    from task1_monthly_prediction.state import GraphState, create_initial_state
    from task1_monthly_prediction.nodes import (
        check_and_prepare_data,
        prepare_data,
        load_month_data,
        predict_initial,
        predict_with_reflection,
        reflect_on_prediction,
        evaluate_results,
    )
    from task1_monthly_prediction.utils.run_governance import RunGovernance
    from task1_monthly_prediction.parallel_components import (
        apply_pipeline_inputs,
        build_parallel_run_params,
        build_predict_initial_item,
        calc_api_workers,
        extract_stage_metrics,
        filter_months_present,
        normalize_dict_result,
        order_results_by_month,
        pick_last_or_none,
    )


STAGES = [
    "data_check",
    "data_prepare",
    "train_preload",
    "train_predict",
    "train_reflect",
    "predict_preload",
    "predict_initial",
    "predict_reflection",
    "evaluate",
]


class ParallelTrainingOptimizer:
    """并行执行优化器"""

    def __init__(self, shop_name: str = None, shop_id: str = None, max_workers: int = 4):
        self.shop_name = shop_name
        self.shop_id = shop_id
        self.max_workers = max_workers

    def _build_load_state(self, base_state: GraphState, phase: str, index: int, months: List[str]) -> GraphState:
        temp_state = base_state.copy()
        temp_state["current_phase"] = phase
        temp_state["current_month_index"] = index
        if phase == "train":
            temp_state["train_months"] = months
        else:
            temp_state["predict_months"] = months
        return temp_state

    def _collect_parallel_results(
        self,
        future_to_key: Dict[concurrent.futures.Future, str],
        *,
        fail_prefix: str,
        success_prefix: str,
        exception_prefix: str,
    ) -> Dict[str, dict]:
        """
        收集并行future结果，统一处理错误与日志。
        约定future返回 (month_key, payload, err)。
        """
        results: Dict[str, dict] = {}
        for future in concurrent.futures.as_completed(future_to_key):
            key = future_to_key[future]
            try:
                month_key, payload, err = future.result()
                if err:
                    print(f"[并行优化] ✗ {fail_prefix} {key} 失败: {err}")
                    continue
                if payload:
                    results[month_key] = payload
                    print(f"[并行优化] ✓ {success_prefix}: {month_key}")
            except Exception as e:
                print(f"[并行优化] ✗ {exception_prefix} {key} 异常: {e}")
        return results

    def preload_months_parallel(self, state: GraphState, phase: str, months: List[str]) -> Dict[str, dict]:
        """并行加载指定阶段所有月份的数据。"""
        if not months:
            return {}

        print(f"[并行优化] 开始并行加载{phase}阶段月份数据: {len(months)}个月")

        def load_single(index: int, month: str) -> Tuple[str, Optional[dict], Optional[str]]:
            temp_state = self._build_load_state(state, phase, index, months)
            result = load_month_data(temp_state)
            if result.get("error"):
                return month, None, result["error"]
            return month, result.get("current_month_data"), None

        month_data: Dict[str, dict] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_month = {
                executor.submit(load_single, idx, month): month for idx, month in enumerate(months)
            }
            month_data = self._collect_parallel_results(
                future_to_month,
                fail_prefix="加载月份",
                success_prefix="已加载月份",
                exception_prefix="加载月份",
            )

        print(f"[并行优化] {phase}阶段数据加载完成: {len(month_data)}/{len(months)}")
        return month_data

    def predict_initial_parallel(
        self,
        state: GraphState,
        months: List[str],
        month_data_dict: Dict[str, dict],
    ) -> Dict[str, dict]:
        """并行执行初始预测。"""
        if not months:
            return {}

        api_max_workers = calc_api_workers(self.max_workers)
        print(f"[并行优化] 开始并行初始预测（并发={api_max_workers}）")

        def predict_single(month: str) -> Tuple[str, Optional[dict], Optional[str]]:
            month_data = month_data_dict.get(month)
            if not month_data:
                return month, None, "缺少月份数据"

            temp_state = state.copy()
            temp_state["current_month_data"] = month_data
            result = predict_initial(temp_state)

            if result.get("error"):
                return month, None, result["error"]

            return month, result.get("current_prediction"), None

        predictions: Dict[str, dict] = {}
        submit_months = filter_months_present(months, month_data_dict)
        with concurrent.futures.ThreadPoolExecutor(max_workers=api_max_workers) as executor:
            future_to_month = {
                executor.submit(predict_single, month): month
                for month in submit_months
            }
            predictions = self._collect_parallel_results(
                future_to_month,
                fail_prefix="预测月份",
                success_prefix="已预测月份",
                exception_prefix="预测月份",
            )

        print(f"[并行优化] 初始预测完成: {len(predictions)}/{len(months)}")
        return predictions

    def reflect_sequential(
        self,
        state: GraphState,
        months: List[str],
        month_data_dict: Dict[str, dict],
        predictions_dict: Dict[str, dict],
    ) -> Tuple[Dict[str, dict], List[dict]]:
        """顺序执行训练阶段反思，保持历史依赖。"""
        reflections = dict(state.get("reflections", {}))
        train_results = list(state.get("train_results", []))

        print("[并行优化] 开始顺序反思阶段")
        for month in months:
            month_data = month_data_dict.get(month)
            prediction = predictions_dict.get(month)
            if not month_data or not prediction:
                print(f"[并行优化] ⚠ 跳过反思月份 {month}（数据不完整）")
                continue

            temp_state = state.copy()
            temp_state["current_month_data"] = month_data
            temp_state["current_prediction"] = prediction
            temp_state["reflections"] = reflections.copy()
            temp_state["train_results"] = train_results.copy()

            try:
                result = reflect_on_prediction(temp_state)
                if result.get("error"):
                    print(f"[并行优化] ✗ 反思失败 {month}: {result['error']}")
                    continue

                if result.get("reflections") is not None:
                    reflections = result["reflections"]
                if result.get("train_results") is not None:
                    train_results = result["train_results"]
                print(f"[并行优化] ✓ 完成反思: {month}")
            except Exception as e:
                print(f"[并行优化] ✗ 反思异常 {month}: {e}")

        print(f"[并行优化] 反思阶段完成: {len(train_results)}条训练结果")
        return reflections, train_results

    def build_predict_initial_results(
        self,
        months: List[str],
        month_data_dict: Dict[str, dict],
        predictions_dict: Dict[str, dict],
    ) -> List[dict]:
        """构建预测阶段初始结果列表（按月份稳定排序）。"""
        results: List[dict] = []
        for month in months:
            month_data = month_data_dict.get(month)
            prediction = predictions_dict.get(month)
            item = build_predict_initial_item(month_data, prediction)
            if item:
                results.append(item)
        return results

    def predict_with_reflection_parallel(
        self,
        state: GraphState,
        months: List[str],
        month_data_dict: Dict[str, dict],
        predictions_dict: Dict[str, dict],
        reflections: Dict[str, dict],
    ) -> List[dict]:
        """并行执行预测阶段反思后预测。"""
        if not months:
            return []

        api_max_workers = calc_api_workers(self.max_workers)
        print(f"[并行优化] 开始并行反思后预测（并发={api_max_workers}）")

        def predict_single(month: str) -> Tuple[str, Optional[dict], Optional[str]]:
            month_data = month_data_dict.get(month)
            prediction = predictions_dict.get(month)
            if not month_data or not prediction:
                return month, None, "缺少月份数据或初始预测"

            temp_state = state.copy()
            temp_state["current_month_data"] = month_data
            temp_state["current_prediction"] = prediction
            temp_state["reflections"] = reflections.copy()
            temp_state["predict_results_with_reflection"] = []

            result = predict_with_reflection(temp_state)
            if result.get("error"):
                return month, None, result["error"]

            batch = result.get("predict_results_with_reflection", [])
            return month, pick_last_or_none(batch), None

        results_by_month: Dict[str, dict] = {}
        submit_months = filter_months_present(months, month_data_dict, predictions_dict)
        with concurrent.futures.ThreadPoolExecutor(max_workers=api_max_workers) as executor:
            future_to_month = {
                executor.submit(predict_single, month): month
                for month in submit_months
            }
            results_by_month = self._collect_parallel_results(
                future_to_month,
                fail_prefix="反思后预测",
                success_prefix="完成反思后预测",
                exception_prefix="反思后预测",
            )

        ordered = order_results_by_month(months, results_by_month)
        print(f"[并行优化] 反思后预测完成: {len(ordered)}/{len(months)}")
        return ordered

    def _stage_exec(self, gov: RunGovernance, stage: str, fn):
        if stage in gov.completed_stages():
            gov.emit("stage_skipped", stage=stage, reason="already_completed")
            return None, True

        gov.mark_stage(stage, "running")
        started = time.perf_counter()
        try:
            result = fn()
            duration = time.perf_counter() - started
            metrics = extract_stage_metrics(result)
            gov.mark_stage(stage, "completed", duration_sec=round(duration, 4), metrics=metrics)
            return result, False
        except Exception as e:
            duration = time.perf_counter() - started
            gov.mark_stage(stage, "failed", duration_sec=round(duration, 4), error=str(e))
            raise

    def _run_state_update_stage(self, gov: RunGovernance, state: GraphState, stage: str, fn) -> None:
        """
        执行阶段并将返回dict合并到state（仅未跳过时），并落checkpoint。
        """
        result, skipped = self._stage_exec(gov, stage, fn)
        if not skipped and result:
            state.update(result)
            gov.save_checkpoint(stage, state)

    def _run_cached_dict_stage(
        self,
        gov: RunGovernance,
        state: GraphState,
        *,
        stage: str,
        tmp_key: str,
        fn,
    ) -> Dict[str, dict]:
        """
        执行返回dict的阶段：
        - 跳过时读取state中的临时缓存；
        - 正常执行时写回缓存并checkpoint。
        """
        result, skipped = self._stage_exec(gov, stage, fn)
        if skipped:
            return state.get(tmp_key, {})
        normalized = normalize_dict_result(result)
        state[tmp_key] = normalized
        gov.save_checkpoint(stage, state)
        return normalized

    def _run_required_state_stage(self, gov: RunGovernance, state: GraphState, stage: str, fn) -> bool:
        """
        运行必须成功的state更新阶段；若state带error则上报并返回False。
        """
        self._run_state_update_stage(gov, state, stage, fn)
        if state.get("error"):
            # data_check/data_prepare 这类阶段可能用 {"error": "..."} 返回失败。
            # 这里需要覆盖掉之前的 completed 标记，避免 run 总览把失败计成成功。
            gov.mark_stage(stage, "failed", error=state.get("error"))
            gov.emit("pipeline_failed", stage=stage, error=state.get("error"))
            return False
        return True

    def _run_data_check_stage(self, gov: RunGovernance, state: GraphState) -> bool:
        return self._run_required_state_stage(
            gov,
            state,
            "data_check",
            lambda: check_and_prepare_data(state),
        )

    def _run_data_prepare_stage(self, gov: RunGovernance, state: GraphState) -> bool:
        return self._run_required_state_stage(
            gov,
            state,
            "data_prepare",
            lambda: prepare_data(state),
        )

    def _run_train_stages(self, gov: RunGovernance, state: GraphState) -> Dict[str, dict]:
        """
        训练阶段：预加载并行 + 初始预测并行 + 反思顺序。
        返回最终reflections。
        """
        train_month_list = state.get("train_months", [])
        train_month_data = self._run_train_preload_stage(gov, state, train_month_list)
        train_predictions = self._run_train_predict_stage(
            gov,
            state,
            train_month_list,
            train_month_data,
        )
        return self._run_train_reflect_stage(
            gov,
            state,
            train_month_list,
            train_month_data,
            train_predictions,
        )

    def _run_train_preload_stage(
        self,
        gov: RunGovernance,
        state: GraphState,
        train_month_list: List[str],
    ) -> Dict[str, dict]:
        return self._run_cached_dict_stage(
            gov,
            state,
            stage="train_preload",
            tmp_key="_tmp_train_month_data",
            fn=lambda: self.preload_months_parallel(state, "train", train_month_list),
        )

    def _run_train_predict_stage(
        self,
        gov: RunGovernance,
        state: GraphState,
        train_month_list: List[str],
        train_month_data: Dict[str, dict],
    ) -> Dict[str, dict]:
        return self._run_cached_dict_stage(
            gov,
            state,
            stage="train_predict",
            tmp_key="_tmp_train_predictions",
            fn=lambda: self.predict_initial_parallel(state, train_month_list, train_month_data),
        )

    def _run_train_reflect_stage(
        self,
        gov: RunGovernance,
        state: GraphState,
        train_month_list: List[str],
        train_month_data: Dict[str, dict],
        train_predictions: Dict[str, dict],
    ) -> Dict[str, dict]:
        reflect_output, skipped = self._stage_exec(
            gov,
            "train_reflect",
            lambda: self.reflect_sequential(
                state,
                train_month_list,
                train_month_data,
                train_predictions,
            ),
        )
        if skipped:
            return state.get("reflections", {})

        reflections, train_results = reflect_output if reflect_output else ({}, [])
        state["reflections"] = reflections
        state["train_results"] = train_results
        gov.save_checkpoint("train_reflect", state)
        return reflections

    def _enter_predict_phase(self, state: GraphState) -> None:
        state["current_phase"] = "predict"
        state["current_month_index"] = 0

    def _run_predict_preload_stage(
        self,
        gov: RunGovernance,
        state: GraphState,
        predict_month_list: List[str],
    ) -> Dict[str, dict]:
        return self._run_cached_dict_stage(
            gov,
            state,
            stage="predict_preload",
            tmp_key="_tmp_predict_month_data",
            fn=lambda: self.preload_months_parallel(state, "predict", predict_month_list),
        )

    def _run_predict_initial_stage(
        self,
        gov: RunGovernance,
        state: GraphState,
        predict_month_list: List[str],
        predict_month_data: Dict[str, dict],
    ) -> Dict[str, dict]:
        predict_initial_raw, skipped = self._stage_exec(
            gov,
            "predict_initial",
            lambda: self.predict_initial_parallel(state, predict_month_list, predict_month_data),
        )
        if skipped:
            return state.get("_tmp_predict_initial_dict", {})

        predict_initial_dict = normalize_dict_result(predict_initial_raw)
        state["predict_results_initial"] = self.build_predict_initial_results(
            predict_month_list,
            predict_month_data,
            predict_initial_dict,
        )
        state["_tmp_predict_initial_dict"] = predict_initial_dict
        gov.save_checkpoint("predict_initial", state)
        return predict_initial_dict

    def _run_predict_reflection_stage(
        self,
        gov: RunGovernance,
        state: GraphState,
        predict_month_list: List[str],
        predict_month_data: Dict[str, dict],
        predict_initial_dict: Dict[str, dict],
        reflections: Dict[str, dict],
    ) -> None:
        predict_reflection_results, skipped = self._stage_exec(
            gov,
            "predict_reflection",
            lambda: self.predict_with_reflection_parallel(
                state,
                predict_month_list,
                predict_month_data,
                predict_initial_dict,
                reflections,
            ),
        )
        if skipped:
            return
        state["predict_results_with_reflection"] = predict_reflection_results or []
        gov.save_checkpoint("predict_reflection", state)

    def _run_predict_stages(self, gov: RunGovernance, state: GraphState, reflections: Dict[str, dict]) -> None:
        """
        预测阶段：预加载并行 + 初始预测并行 + 反思后预测并行。
        """
        self._enter_predict_phase(state)

        predict_month_list = state.get("predict_months", [])
        predict_month_data = self._run_predict_preload_stage(
            gov,
            state,
            predict_month_list,
        )

        predict_initial_dict = self._run_predict_initial_stage(
            gov,
            state,
            predict_month_list,
            predict_month_data,
        )

        self._run_predict_reflection_stage(
            gov,
            state,
            predict_month_list,
            predict_month_data,
            predict_initial_dict,
            reflections,
        )

    def _run_evaluate_stage(self, gov: RunGovernance, state: GraphState) -> None:
        self._run_state_update_stage(gov, state, "evaluate", lambda: evaluate_results(state))

    def _init_run_context(
        self,
        *,
        shop_name: Optional[str],
        shop_id: Optional[str],
        train_months: Optional[List[str]],
        predict_months: Optional[List[str]],
        skip_train: bool,
        input_code: Optional[str],
        resume_run_id: Optional[str],
    ) -> Tuple[RunGovernance, GraphState]:
        params = build_parallel_run_params(
            shop_name=shop_name,
            shop_id=shop_id,
            train_months=train_months,
            predict_months=predict_months,
            skip_train=skip_train,
            max_workers=self.max_workers,
            input_code=input_code,
        )

        if resume_run_id:
            gov = RunGovernance.attach_existing(resume_run_id)
            restored_state, _ = gov.load_latest_checkpoint()
            state = restored_state if restored_state else create_initial_state(
                shop_name=shop_name,
                shop_id=shop_id,
                input_code=input_code,
            )
            self._rehydrate_satellite_payload_if_needed(state, gov)
        else:
            state = create_initial_state(shop_name=shop_name, shop_id=shop_id, input_code=input_code)
            gov = RunGovernance.create_new(
                shop_name=shop_name,
                shop_id=shop_id,
                mode="parallel",
                params=params,
            )

        return gov, state

    def _rehydrate_satellite_payload_if_needed(self, state: GraphState, gov: RunGovernance) -> None:
        """
        checkpoint恢复后按需回填卫星图base64。
        save_checkpoint阶段会压缩该字段以减少IO体积。
        """
        current = state.get("satellite_image_base64")
        if isinstance(current, str) and current:
            return

        shop_name = state.get("shop_name")
        if not shop_name:
            return

        try:
            try:
                from utils.data_loader import DataLoader
            except ModuleNotFoundError:
                from task1_monthly_prediction.utils.data_loader import DataLoader

            satellite_base64 = DataLoader(shop_name).load_satellite_base64()
            if satellite_base64:
                state["satellite_image_base64"] = satellite_base64
                gov.emit(
                    "satellite_rehydrated",
                    source="data_loader",
                    payload_len=len(satellite_base64),
                )
        except Exception as exc:
            gov.emit("satellite_rehydrate_failed", error=str(exc))

    def _execute_pipeline(self, gov: RunGovernance, state: GraphState) -> GraphState:
        if not self._run_data_check_stage(gov, state):
            return state
        if not self._run_data_prepare_stage(gov, state):
            return state

        reflections = self._run_train_stages(gov, state)
        self._run_predict_stages(gov, state, reflections)
        self._run_evaluate_stage(gov, state)
        gov.emit("pipeline_completed", run_id=gov.run_id)
        return state

    def run_full_pipeline(
        self,
        shop_name: str = None,
        shop_id: str = None,
        train_months: List[str] = None,
        predict_months: List[str] = None,
        skip_train: bool = False,
        input_code: str = None,
        resume_run_id: str = None,
    ) -> GraphState:
        """运行全流程：训练并行 + 反思顺序 + 预测并行。"""
        gov, state = self._init_run_context(
            shop_name=shop_name,
            shop_id=shop_id,
            train_months=train_months,
            predict_months=predict_months,
            skip_train=skip_train,
            input_code=input_code,
            resume_run_id=resume_run_id,
        )

        gov.activate()
        state["run_id"] = gov.run_id
        apply_pipeline_inputs(
            state,
            train_months=train_months,
            predict_months=predict_months,
            skip_train=skip_train,
            input_code=input_code,
        )

        print(f"[治理] run_id: {gov.run_id}")

        try:
            return self._execute_pipeline(gov, state)

        except Exception as e:
            state["error"] = str(e)
            gov.emit("pipeline_exception", error=str(e))
            return state
        finally:
            gov.deactivate()

    async def run_full_pipeline_async(
        self,
        shop_name: str = None,
        shop_id: str = None,
        train_months: List[str] = None,
        predict_months: List[str] = None,
        skip_train: bool = False,
        input_code: str = None,
        resume_run_id: str = None,
    ) -> GraphState:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self.run_full_pipeline,
            shop_name,
            shop_id,
            train_months,
            predict_months,
            skip_train,
            input_code,
            resume_run_id,
        )


def run_parallel_prediction_workflow(
    shop_name: str = None,
    shop_id: str = None,
    train_months: List[str] = None,
    predict_months: List[str] = None,
    skip_train: bool = False,
    input_code: str = None,
    max_workers: int = 4,
    resume_run_id: str = None,
) -> GraphState:
    """任务1并行主入口。"""
    print(f"{'='*60}")
    print("任务1并行执行: 训练并行 + 反思顺序 + 预测并行")
    print(f"并发线程上限: {max_workers}")
    print(f"{'='*60}")

    optimizer = ParallelTrainingOptimizer(
        shop_name=shop_name,
        shop_id=shop_id,
        max_workers=max_workers,
    )
    return optimizer.run_full_pipeline(
        shop_name=shop_name,
        shop_id=shop_id,
        train_months=train_months,
        predict_months=predict_months,
        skip_train=skip_train,
        input_code=input_code,
        resume_run_id=resume_run_id,
    )


def run_parallel_training(
    shop_name: str = None,
    shop_id: str = None,
    strategy: str = "mixed",
    max_workers: int = 4,
) -> Optional[dict]:
    """
    兼容旧接口：保留函数名，内部切换为新并行执行器。
    """
    final_state = run_parallel_prediction_workflow(
        shop_name=shop_name,
        shop_id=shop_id,
        max_workers=max_workers,
    )
    return final_state if final_state and not final_state.get("error") else None


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="任务1并行执行")
    parser.add_argument("--shop", type=str, help="店铺名称")
    parser.add_argument("--shop-id", type=str, help="店铺ID")
    parser.add_argument("--workers", type=int, default=4, help="最大并发数")
    parser.add_argument("--skip-train", action="store_true", help="跳过训练阶段")
    parser.add_argument("--resume-run-id", type=str, default=None, help="从历史run_id断点续跑")

    args = parser.parse_args()

    result = run_parallel_prediction_workflow(
        shop_name=args.shop,
        shop_id=args.shop_id,
        max_workers=args.workers,
        skip_train=args.skip_train,
        resume_run_id=args.resume_run_id,
    )

    if result and not result.get("error"):
        print(f"✓ 并行执行完成 (run_id={result.get('run_id')})")
    else:
        print(f"✗ 并行执行失败: {result.get('error') if result else '未知错误'}")
