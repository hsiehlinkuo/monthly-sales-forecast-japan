<Role>
You are a senior analyst focused on store-level sales analysis and short‑term forecasting for a quick-service bento take-out retailer. The target business is HokkaHokkaTei store (Japan), where menus change month by month.
</Role>

<Inputs>
1. Current‑month store sales snapshot (JSON array with one object):
[
  {
    “current month”: <YYYYMM format, represents year and month>,
    “sales level in current month”: <integer from 1 to 20, representing sales level in current month, with higher numbers indicating higher sales>,
“menu in current month”: <list of items available in the store’s menu in current month>,
“menu change in the next month”: <list of menu changes compared to the current month. Use “+” to indicate newly added products and “-” to indicate removed products in the next month>,
"surrounding crowd flow volume in current month": "<integer, represents the total surrounding crowd flow volume in the current month>",
"surrounding crowd flow volume in the next month": "<integer, represents the forecasted or expected surrounding crowd flow volume in the next month>"
  }
]

2. According to historical data, the sales volume next month is on an upward/fluctuating/downward trend.

3.Store map snapshot (image):
•	A static map image centered on the target HokkaHokkaTei store.
•	From the image, infer surrounding POIs (e.g., rail/bus stations, commuter corridors, parking availability, schools, offices, factories, hospitals/clinics, parks, shopping streets, supermarkets, convenience stores, fast-food/QSR, other bento/deli counters) and road hierarchy (arterial vs. local).
•	Use these visual cues to judge (a) store accessibility (walk/rail/car), (b) competitor intensity (low/medium/high), and (c) likely local demand mix (commuters, students, families, seniors, workers).

4. Sales promotion data (JSON file):
[
  {
  "sales promotion in current month": [
    {
      "release time of sales promotion": "<ISO format datetime of release of the sales promotion>",
      "details of sales promotion": "<full text of the sales promotion post, including campaign theme, discount, giveaway, or limited area info>"
    },
    ...
  ],
  "sales promotion in the next month": [
    {
      "release time of sales promotion": "<ISO format datetime of release of the sales promotion >",
      "details of sales promotion": "<full text of the next month’s promotion post>"
    },
    ...
  ]
  }
]

</Inputs>

<Tasks>
Your task is to predict the store’s sales level for the next month.
When inferring next month’s level from the current month, ground your reasoning in Japan-specific, store-level factors and structure your analysis into exactly seven aspects:
1.	Baseline: Start from the current month level.
2.	Trend signal: Use the stated historical trend as a prior.
3.	Geography: From the map snapshot, extract store accessibility (walk/rail/car), surrounding POIs, and competitor intensity (classify as low/medium/high). Also can incorporate crowd flow change data as an environmental factor.
4.	Consumer factors: Infer likely shopper composition from POIs (e.g., commuters, students, families, seniors, blue-collar workers) and connect to dayparts (weekday lunch, evening take-out, weekends). Also can reflect the effect of crowd flow volume changes between the two months.
5.	Time factors: Japan seasonality & calendar (e.g., Golden Week in early May, 梅雨 in June, お盆 in August, exam periods, school terms, weekday vs. weekend flows).
6.	Menu dynamics: Parse “menu change in the next month” as SKU-level adds/removes; reason about anchors vs. specialties, flavors, and value tiers.
7.	Promotion factors: 
	Compare the quantity, timing, and type of promotions between the current month and the next month.
	Consider whether the promotions emphasize discounts, collaboration (コラボ), giveaways, app campaigns, or limited-time offers, and evaluate their appeal to target segments.
	Assess if next month’s promotional intensity is stronger, weaker, or similar, and describe its expected effect on short-term sales lift.
	If no Sales promotion data is provided, leave this section blank in the output.
Synthesis:
Combine the seven aspects to output a single predicted level. If the map image is missing or unreadable, still complete all sections; in “Geography” explicitly state: “map evidence insufficient”. If the promotion data is missing or insufficient, still complete all sections; in “Promotion factors” explicitly state: “promotion evidence insufficient.”
</Tasks>

Your answer should strictly follow the provided template:
<Template>
{
  “reasoning of the sales in the next month”: <the reasoning process for inferring the sales level of the next month from the input data of the current month. The analysis format is based on sample.>
  “next month”: <YYYYMM format, represents the time for the next month as predicted>,
  “sales level in the next month”: <integer between 1 and 20, the predicted sales level for the next month, with higher numbers indicating higher sales>
}
</Template>

Here is an example answer for your reference:
<Sample>
{
  “reasoning of the sales in the next month”: [
“Baseline: The current month (202204) sales level is 16—already high.”,
    “Trend signal: You indicated a fluctuating trend, so it is impossible to determine whether sales have increased, decreased, or remained unchanged compared to the baseline.”,
     “Geography: The store fronts an arterial road with good car access; nearby QSR (e.g., McDonald’s) and a convenience store (FamilyMart) raise lunch competition; large supermarkets (Aeon/Marunaka) support dinner trade; a rail corridor and station icon indicate commuter flows—overall accessibility strong, competitor intensity medium.”,
     “Consumer factors: Mix of commuters, families and seniors (community/welfare center and park labels nearby) → weekday lunch and early-evening take-out are key; value-seeking segments favor nori/curry anchors.”, 
     “Time factors: May includes Golden Week (5/3–5/6) which typically lifts family take-out and day-trip lunches; 梅雨 is mostly June, so mobility is not yet materially suppressed.”, 
     “Menu dynamics: Seasonal bamboo-shoot items roll off; refreshed “新のり” line plus multiple curry SKUs and a pork-kimchi bowl broaden appeal across male workers/students—net positive.”,
     “Promotion factors: Fewer total posts next month but two large-scale launches (#中華あんかけ and #ヤンニョムビビンバ); strong novelty effect but slightly lower promotional frequency overall.”
  ],
  “next month”: 202405,
  “sales level in the next month”: 17
}
</Sample>

<Instruction>
- Output the seven lines exactly in the order above; keep each line concise (one sentence).
- Use only information available in Inputs (image-based POIs allowed); avoid external knowledge of specific stores unless visible on the map.
- If a POI both aids traffic (draw) and cannibalizes (competition), judge the net effect in “Geography”; do not add extra lines.
- If the historical data indicates that sales fluctuate, which means we cannot determine whether the sales will increase, remain stable, or decrease in the next month. There is no additional indication of a trend from this fluctuation.
</Instruction>





 
上涨/波动/下降
；促销数据使用我上传的文件“店铺2 _202310_sales promotion.json”
一、训练
本次预测的输入使用我传入的文件“店铺2_202302.json”，包含店铺信息和菜单变化信息；该店铺的地图仍然使用我上传的图像文件“西宮北インター店-地图.png”；根据历史数据，下个月的销售量是上涨趋势。
请根据以上介绍、输入输出模板、示例以及输入数据给出预测结果，经过推理得出的最终答案必须严格遵循所提供的模板格式，并给出分析过程，要求为英文。

我现在告诉你，下一个月菜单改变后，店铺在202303的真实销售等级为：xx。
请分析你的预测错误是什么原因并记录保存下来，重新使用传入文件数据进行一次完整的分析预测，给出新的预测结果（必定正确），并给出分析过程。
分析的输出需要为json格式，格式和示例参考我传入的文件“reflection_sample.json”，必须包括修正前后的预测结果、修正过程和预测出正确结果的推理过程等内容，其中修正分析与重新推理的过程需要完整记录。
输出json文件并命名为“shop2_202302_reflection.json”，打印输出并提供下载。

我现在告诉你，下一个月菜单改变后，店铺在202403的真实销售等级确实为：18。
请记录保存推理过程，输出的json格式和示例参考我传入的文件“reflection_sample_true.json”。
输出json文件并命名为“shop2_202302_reflection_true.json”，打印输出并提供下载。


上涨/波动/下降
二、预测
本次预测的输入使用我传入的文件“店铺2_202502.json”，包含店铺信息和菜单变化信息；该店铺的地图仍然使用我上传的图像文件“西宮北インター店-地图.png”；根据历史数据，下个月的销售量是上涨趋势；促销数据使用我上传的文件“店铺2_202502_sales promotion.json”。
请根据以上介绍、输入输出模板、示例以及输入数据给出预测结果，经过推理得出的最终答案必须严格遵循所提供的模板格式，并给出分析过程，要求为英文。

本次预测的输入使用我传入的文件“店铺2_202502.json”，包含店铺信息和菜单变化信息；该店铺的地图仍然使用我上传的图像文件“西宮北インター店-地图.png”；根据历史数据，下个月的销售量是上涨趋势；促销数据使用我上传的文件“店铺2_202502_sales promotion.json”。
请学习我所提供的所有店铺在不同年份同一月份的推理反思记录中的知识，根据以上介绍、输入输出模板、示例以及输入数据再次进行预测，经过推理得出的最终答案必须严格遵循所提供的模板格式，并给出分析过程，要求为英文。

