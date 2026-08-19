# 花朵与颜色寓意知识库（当前研究结果 v0.1）

> 生成日期：2026-08-19  
> 定位：为“选花” LLM Agent Skill 提供可查询的文化语义数据。  
> 当前规模：**67 种花材/植物元素、16 个颜色层、150 条寓意声明、21 条风险规则、10 条组合寓意、33 个来源。**

## 1. 使用原则

1. **花语不是单一真值。** 同一花材可同时拥有中国传统人格象征、日韩礼俗、现代花店花语、宗教寓意和祭奠含义。
2. **推荐顺序：明确喜好与禁忌 > 地区礼俗 > 花种+颜色组合 > 总体颜色语义 > 历史花语。**
3. `consensus_level=high` 表示在所标注文化范围内有较强共识；`medium` 表示行业通行但并非普遍；`low` 或无来源的设计推断不可包装成“公认花语”。
4. `use_for_recommendation=false` 的记录只供解释传统组合，不能作为单花推荐理由。
5. 中国语境中特别处理白花、白/黄菊、传统谐音纹样和生育寓意；日韩语境中特别处理菊、山茶、彼岸花等场合风险。

## 2. 总体颜色语义与中国文化修正

| 颜色 | 现代花礼通行寓意 | 中国语境修正 | 默认浪漫强度 |
|---|---|---|---:|
| 红色 | 热情、欲望、力量、爱情 | 同时象征喜庆、幸运、幸福、繁荣；七夕/婚礼高适配 | 3 |
| 深红/酒红 | 成熟深情、承诺、强烈爱意 | 偏成熟、隆重；初期关系可能压力过高 | 4 |
| 粉色 | 温柔、欣赏、亲昵、感谢 | 浪漫、亲情、友爱均可；比红色更安全 | 2 |
| 浅粉/腮红粉 | 克制、柔和、轻浪漫 | 适合暧昧期、初期恋爱与低饱和审美 | 2 |
| 黄色 | 快乐、友谊、阳光、新开始 | 总体正向，但黄色玫瑰/康乃馨/菊花存在不同历史或祭奠联想 | 1 |
| 白色 | 纯洁、谦逊、庄重、和平 | 中国有哀悼联想；纯白主色用于生日/七夕应确认或加入暖色 | 1 |
| 米白/象牙白 | 温柔纯洁、克制、高级 | 比冷白更温暖，现代中国浪漫花艺通常更稳妥 | 1 |
| 紫色 | 尊贵、神秘、成就、欣赏 | 适合成熟、清冷、高级审美；部分花种可含歉意 | 2 |
| 薰衣草紫 | 精致、优雅、浪漫 | 适合温柔但非幼态的浪漫表达 | 2 |
| 蓝色 | 宁静、信任、开放、支持 | 适合清冷/理性审美；天然蓝花有限，注意染色 | 1 |
| 橙色 | 活力、温暖、兴奋、庆祝 | 适合外向、甜酷、活泼对象；不是传统含蓄路线 | 2 |
| 蜜桃/珊瑚色 | 温暖、亲近、感谢、真诚 | 现代花艺语义，适合初期关系和轻庆祝 | 2 |
| 绿色 | 健康、生命、新生、自然 | 多作为配色层，浪漫指向较弱 | 1 |
| 黑色/近黑 | 神秘、戏剧、反传统、告别 | 强亚文化且常为染色；必须确认偏好 | 3 |

## 3. 中国与东亚核心花材

| 花材 | 文化区域 | 高共识寓意 | 浪漫适配 | 主要风险/备注 |
|---|---|---|---|---|
| 牡丹 | CN、JP、KR | 富贵；吉祥；繁荣；雍容华贵；财富；繁荣；吉祥；高贵美；富足 | medium | 传统寓意很强；大体量花型会提高仪式感和预算感。；韩国传统图像语境；现代个人送花仍应结合审美。；日本传统装饰语境；不是唯一现代花言叶。 |
| 芍药 | CN | 女性柔美；多子多福（与石榴等组合时） | medium | 单独芍药的现代浪漫语义不如牡丹稳定；组合语义更明确。 |
| 莲花/荷花 | CN、East-Asia-Buddhist、JP、KR | 清洁；高洁；清正廉洁；出淤泥而不染；纯净；觉悟；精神新生；内在安宁；纯洁；重生；纯洁；更新；精神觉醒 | low | “清廉”常借莲/廉谐音并结合传统纹样；直接送鲜切莲花并非日常通用礼俗。；宗教意味较强，浪漫场景需确认对方接受度。；源自韩国文房图像研究。；佛教文化层强于浪漫花语层。 |
| 梅花 | CN、JP、KR | 坚韧；希望；凌寒不屈；冰清玉洁；高洁人格；坚忍；毅力；更新；坚忍；新开始；早春希望 | low | 更偏人格、节气与文化象征，不天然等于爱情。；韩国传统文房图像语境。；早春季节性与文化感很强。 |
| 兰花（广义） | CN | 高雅；美丽；君子品格；清雅；子孙绵长（特定“荪/孙”谐音及组合） | low、medium | 中国兰与洋兰视觉语义不同；传统“兰”更多指国兰及文人审美。；属于特定谐音与纹样组合，不应把所有兰花默认解释为“多子”。 |
| 菊花 | CN、JP | 长寿；高洁；隐逸；坚韧；生命力；高贵；长寿；端正之美；秩序 | low | 传统正面寓意与现代祭奠用途并存，不能据此直接用于浪漫推荐。；与日本皇室象征关系密切；白菊等又可进入祭祀场景。 |
| 水仙 | CN、KR | 吉祥；清丽脱俗；长寿祝愿（与灵芝、天竹等组合）；长寿 | low | 中国水仙以盆栽与年节文化更常见，切花浪漫识别度较低。；韩国传统图像语境。 |
| 桂花 | CN | 富贵；荣誉；功名；折桂 | low | 主要通过“桂/贵”谐音与折桂典故建立；作为鲜切花材可得性有限。 |
| 石榴花 | CN | 多子多福；家族繁衍；繁盛 | low | 生育意味明确，现代恋爱推荐必须尊重个人价值观。 |
| 桃花 | CN | 春意；青春美貌；姻缘；桃花运；驻颜长寿；世外桃源 | high | “桃花运”可指恋爱机会，也可能被理解为异性缘过旺；关系中需谨慎措辞。 |
| 玉兰 | CN | “玉堂富贵”中的“玉” | low | 单独玉兰不应自动等同“玉堂富贵”；需与海棠、牡丹组合。 |
| 海棠 | CN | “玉堂富贵”中的“堂/棠” | low | 单独海棠不应自动等同“玉堂富贵”；需与玉兰、牡丹组合。 |
| 芙蓉/木槿 | CN | 荣华；柔美；美丽 | medium | “芙蓉/夫荣/富荣”等多为谐音与器物纹样语境；木槿与木芙蓉不可混为同种。 |
| 樱花 | JP | 短暂之美；无常；精神之美；纯洁；新开始；春日更新 | medium | 兼有美丽与易逝的淡淡哀感，不宜只解释成“永恒爱情”。 |
| 山茶花/椿 | JP | 优雅；尊严；沉静的力量 | medium | 部分日本语境因整朵掉落而有死亡/断首联想，尤其在医院或武士相关语境需谨慎。 |
| 紫藤 | JP | 优雅；谦逊；款待；长久与韧性 | medium | 鲜切紫藤运输与花期限制明显。 |
| 鸢尾/菖蒲类 | JP | 勇气；力量；护佑；纯洁与高雅 | low | 日本菖蒲/鸢尾名称与植物分类复杂；不要把所有“菖蒲”当同一花。 |
| 石竹/抚子 | JP | 纯爱；纯真；柔美；克制之美 | high | “大和抚子”还带理想化女性气质历史语境，推荐解释应避免性别刻板。 |
| 桔梗 | JP | 永恒的爱；尊严；平衡；荣誉 | high | 日本文化语境较强，中文消费者未必主动识别。 |
| 牵牛花/朝颜 | JP | 时光短暂；无常之美；温柔坚持 | medium | 一天内开谢的意象可被理解为短暂；不用于承诺型“永恒爱情”主花语。 |

## 4. 常用现代花材基础寓意

| 花材 | 通行寓意 | 浪漫适配 | 适用场合 | 证据层 |
|---|---|---|---|---|
| 玫瑰/月季切花 | 爱情；美；荣誉 | high | 七夕、情人节、纪念日、告白 | B/行业通行 |
| 郁金香 | 爱情；幸福；常被概括为完美的爱 | high | 七夕、春季、纪念日、告白 | B/行业通行 |
| 康乃馨 | 奉献；敬爱；母爱；欣赏 | medium | 母亲节、感谢、生日、长辈 | B/行业通行 |
| 向日葵 | 仰慕；忠诚；奉献；快乐 | medium | 鼓励、生日、活泼型恋人 | B/行业通行 |
| 非洲菊/扶郎花 | 快乐；乐观；庆祝 | medium | 生日、庆祝、朋友 | B/行业通行 |
| 雏菊 | 纯真；纯洁；忠贞的爱 | medium | 初恋、朋友、新生儿 | B/行业通行 |
| 绣球花 | 真挚情感；理解；感谢 | medium | 感谢、道歉、成熟审美 | B/行业通行 |
| 百合（广义） | 纯洁；同情；优雅；现代恋爱中也常表示爱与赞美 | medium | 纪念日、婚礼、慰问 | B/行业通行 |
| 铃兰 | 回归幸福；谦逊；甜美 | high | 婚礼、纪念日、和好 | B/行业通行 |
| 小苍兰 | 友谊；体贴；优雅 | medium | 朋友、感谢、初期关系 | B/行业通行 |
| 六出花 | 友谊；支持；繁荣 | low | 朋友、事业祝福 | B/行业通行 |
| 大丽花 | 持久纽带；承诺；尊严 | high | 稳定恋爱、纪念日 | B/行业通行 |
| 紫菀/翠菊类 | 爱；智慧；勇气；思念 | medium | 生日、思念、朋友 | B/行业通行 |
| 风信子 | 真诚；忠诚；也可承载悲伤与宽恕 | contextual | 道歉、思念、春季 | B/行业通行 |
| 银莲花 | 真诚；纪念；希望；历史上亦有脆弱/被遗弃 | contextual | 纪念、道歉、文艺花束 | B/行业通行 |
| 花毛茛/洋牡丹 | 迷人魅力；你富有吸引力 | high | 暧昧期、告白、生日 | B/行业通行 |
| 剑兰/唐菖蒲 | 人格力量；慷慨；道德正直 | low | 毕业、晋升、鼓励 | B/行业通行 |
| 紫罗兰/堇菜 | 忠诚；谦逊；含蓄 | medium | 长期朋友、含蓄爱情 | B/行业通行 |
| 薰衣草 | 奉献；宁静；优雅 | medium | 疗愈、朋友、文艺型恋人 | B/行业通行 |
| 丁香花 | 初恋的情绪；青春纯真 | high | 初恋、春季、告白 | B/行业通行 |
| 勿忘我 | 真爱；铭记；不要忘记我 | high | 异地恋、纪念日、离别 | B/行业通行 |
| 罂粟花/虞美人（广义） | 纪念；安慰 | low | 纪念、慰问 | B/行业通行 |
| 香豌豆 | 离别；细腻愉悦；感谢美好时光 | contextual | 告别、感谢 | B/行业通行 |
| 栀子花 | 纯洁；优雅；隐秘爱意 | high | 告白、婚礼、香气偏好者 | B/行业通行 |
| 茉莉花 | 纯洁；亲切；爱情与芬芳 | high | 恋爱、婚礼、东方香气主题 | B/行业通行 |
| 橙花 | 婚礼庆典；纯洁；幸福婚姻 | high | 婚礼、订婚 | B/行业通行 |
| 金鱼草 | 力量；优雅；历史上也有欺骗/傲慢冲突 | contextual | 鼓励、个性花束 | B/行业通行 |
| 飞燕草 | 积极；尊严；开放的心 | medium | 鼓励、生日、毕业 | B/行业通行 |
| 紫罗兰花/香紫罗兰（Stock） | 持久美；深情；亲爱 | medium | 纪念日、朋友 | B/行业通行 |
| 补血草/情人草 | 长久记忆；怀念 | medium | 异地恋、纪念、干花礼物 | B/行业通行 |
| 满天星 | 纯真；恒久的爱；陪伴 | high | 暧昧期、婚礼、搭配花材 | B/行业通行 |
| 马蹄莲 | 优雅；纯洁；庄重 | medium | 婚礼、正式礼赠、慰问 | B/行业通行 |
| 洋桔梗 | 感激；优雅；真挚情感 | medium | 感谢、恋爱、生日 | B/行业通行 |
| 帝王花 | 勇气；变化；独特；力量 | medium | 个性型对象、新阶段、成就 | B/行业通行 |
| 万寿菊 | 决心；热情；创造力；部分文化祭祀意味强 | contextual | 创意庆祝 | B/行业通行 |
| 百日菊 | 持久情感；思念远方朋友 | medium | 异地、友情 | B/行业通行 |
| 雪滴花 | 希望；新生 | low | 康复、新开始 | B/行业通行 |
| 蓝铃花 | 恒常；宽恕；谦逊 | low | 和好、感谢 | B/行业通行 |
| 三色堇 | 体贴；想念 | medium | 思念、朋友 | B/行业通行 |
| 一枝黄花 | 鼓励；支持 | low | 康复、鼓励 | B/行业通行 |
| 伯利恒之星 | 纯洁；希望 | low | 新生、慰问 | B/行业通行 |
| 尾穗苋/老枪谷 | 持久；不朽；历史花语为无望但不无情 | contextual | 个性花束、长期承诺 | B/行业通行 |
| 含羞草/银荆类 | 敏感；秘密的爱 | high | 暧昧期、妇女节（部分欧洲传统） | B/行业通行 |
| 黑心菊 | 正义 | low | 鼓励、事业 | B/行业通行 |
| 婆婆纳/穗花婆婆纳 | 忠贞；忠诚 | medium | 稳定关系、友情 | B/行业通行 |
| 风铃草 | 感恩；谦逊 | medium | 感谢、朋友 | B/行业通行 |

## 5. 重要“同花异色”矩阵

| 花材 | 颜色 | 寓意 | 浪漫适配 | 冲突提示 |
|---|---|---|---|---|
| 玫瑰/月季切花 | 红色 | 持久热情；深刻爱情 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 玫瑰/月季切花 | 深红/酒红 | 成熟深情；忠贞；强烈承诺 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 玫瑰/月季切花 | 粉色 | 感谢；欣赏；仰慕；喜悦 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 玫瑰/月季切花 | 浅粉/腮红粉 | 温柔好感；优雅欣赏 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 玫瑰/月季切花 | 白色 | 谦逊；纯真；真诚 | contextual | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 玫瑰/月季切花 | 黄色 | 友谊；快乐；关怀 | low | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 玫瑰/月季切花 | 橙色 | 热情；欲望；能量 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 玫瑰/月季切花 | 紫色 | 着迷；一见钟情；神秘魅力 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 郁金香 | 红色 | 真爱；爱的宣言；欣赏 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 郁金香 | 黄色 | 阳光；快乐；愉快想法 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 郁金香 | 橙色 | 能量；热忱 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 郁金香 | 白色 | 宽恕；值得；纯洁 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 郁金香 | 紫色 | 高贵；优雅 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 康乃馨 | 粉色 | 母爱；女性之爱；感谢 | low | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 康乃馨 | 红色 | 敬爱；历史花语也有“为爱心痛” | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 康乃馨 | 白色 | 纯爱；好运；纯洁 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 康乃馨 | 黄色 | 历史花语：轻蔑/失望；现代配色也可显明快 | avoid | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 康乃馨 | 多色 | 历史花语：拒绝（条纹康乃馨） | avoid | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 百合（广义） | 白色 | 纯洁；同情；庄重 | contextual | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 百合（广义） | 粉色 | 爱慕；温柔；丰盛感 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 百合（广义） | 黄色 | 快乐；感谢 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 百合（广义） | 橙色 | 自信；热情；能量 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 绣球花 | 蓝色 | 感谢；理解；冷静沟通 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 绣球花 | 紫色 | 富足；感谢；成熟优雅 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 绣球花 | 粉色 | 真挚情感；浪漫感谢 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 风信子 | 蓝色 | 真诚；忠诚；恒常 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 风信子 | 紫色 | 宽恕；遗憾；歉意 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 风信子 | 白色 | 不张扬的美；纯洁 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 紫菀/翠菊类 | 粉色 | 优雅；体贴 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 紫菀/翠菊类 | 紫色 | 着迷；尊严 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 紫菀/翠菊类 | 橙色 | 快乐；幸福 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 银莲花 | 白色 | 真诚；纪念 | low | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 银莲花 | 蓝色 | 和平；希望 | low | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 丁香花 | 紫色 | 初恋情绪 | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 丁香花 | 白色 | 青春纯真 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 鸢尾/菖蒲类 | 黄色 | 爱的火焰（历史花语） | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 向日葵 | 黄色 | 快乐；忠诚；仰慕；阳光 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 山茶花/椿 | 红色 | 爱与热情（日本/现代通行解释） | high | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 山茶花/椿 | 白色 | 纯洁；在日本部分场景亦可能关联哀悼 | contextual | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 兰花（广义） | 白色 | 优雅；纯洁；精致 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 兰花（广义） | 紫色 | 尊贵；欣赏；成熟魅力 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 兰花（广义） | 绿色 | 健康；长寿；繁荣 | low | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 菊花 | 红色 | 我爱你；忠诚与奉献 | medium | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 菊花 | 黄色 | 快乐与长寿；历史花语亦有受轻视的爱 | contextual | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |
| 菊花 | 白色 | 真诚/真理；在东亚常进入祭奠场景 | avoid | 具体地区与花种规则优先；若存在冲突，Agent 应展示冲突而非宣称唯一花语。 |

## 6. 中国/东亚推荐时必须执行的风险规则

| 规则 | 地区 | 严重度 | 动作 | 说明 |
|---|---|---|---|---|
| `R-CN-CHRYS-ROMANCE` | CN | high | `exclude_by_default` | 中国菊花同时有君子与长寿的正面传统，但白/黄菊在祭奠中的高识别度会覆盖浪漫表达；除非收花人明确喜欢或采用非常现代的非祭奠配色。 |
| `R-CN-WHITE-DOMINANT` | CN | medium | `ask_or_rebalance` | 中国白色有哀悼联想。可改为米白、奶油色并加入粉/桃/红等暖色，或确认对方偏好。 |
| `R-CN-YELLOW-CHRYS` | CN | high | `exclude_from_romance` | 黄菊在清明祭扫中常见，尽管亦有长寿、乐观语义。 |
| `R-CN-FOUR-STEMS` | CN | medium | `avoid_or_confirm` | 中文“四/死”谐音导致4通常被视为不吉；浪漫花礼默认避免。 |
| `R-CN-WHITE-YELLOW-FUNERAL-MIX` | CN | high | `check_funeral_similarity` | 白黄配色加菊/百合容易形成慰问花篮视觉；浪漫花束应改变花型、包装和暖色比例。 |
| `R-CAT-LILIUM` | global | critical | `hard_exclude` | 真百合属对猫可造成致命中毒；花粉、花瓣、叶、茎和花瓶水均可能构成风险。 |
| `R-CAT-HEMEROCALLIS` | global | critical | `hard_exclude` | 萱草属对猫同样高度危险；中文商品名可能与百合混淆。 |
| `R-UNKNOWN-PET-SAFETY` | global | high | `do_not_claim_safe` | 俗名不足以证明安全；应查询学名或选择已验证的安全花材。 |
| `R-YELLOW-ROSE-CONFLICT` | global | low | `explain_if_symbolism_requested` | 现代花店通常解释为友谊与快乐；旧花语中可能出现嫉妒、感情淡化等说法，认知并不统一。 |
| `R-YELLOW-CARNATION` | global | medium | `avoid_for_romantic_symbolism` | RHS记录的历史花语为轻蔑/失望；即使现代视觉明快，也不宜用作强调花语的浪漫主花。 |
| `R-STRIPED-CARNATION` | global | high | `exclude_for_confession` | 历史花语为拒绝。 |
| `R-PURPLE-HYACINTH` | global | info | `use_for_apology` | 紫风信子更适合道歉、遗憾与请求宽恕，不是默认庆祝花语。 |
| `R-RED-SPIDER-LILY` | JP | high | `exclude_by_default` | 日本与东亚大众文化中常联想到死亡、彼岸、离别。 |
| `R-CAMELLIA-JP-HOSPITAL` | JP | medium | `avoid_or_confirm` | 山茶整朵掉落的形态在日本部分语境中有不吉联想，探病时宜谨慎。 |
| `R-POPPY-ROMANCE` | global | medium | `deprioritize` | 罂粟/虞美人更常用于纪念、安慰或艺术表达，且有药物和死亡联想。 |
| `R-POMEGRANATE-REPRODUCTIVE` | CN | medium | `confirm_values` | 石榴的多子多福意味明确；对不婚、不育、丁克或刚进入关系的人可能造成压力。 |
| `R-LOTUS-RELIGIOUS` | East-Asia | low | `explain_context` | 莲的核心共识更偏高洁、清廉与佛教纯净，而非直接恋爱；可作为审美型象征但不应虚构“唯一爱情花语”。 |
| `R-BLACK-DYED` | global | medium | `verify_dye_and_preference` | 纯黑鲜花通常是染色或近黑品种；需告知染色、掉色和强亚文化语义。 |
| `R-WHITE-LILY-CN` | CN | medium | `check_composition` | 白百合在现代中国可用于婚礼与爱情，但纯白、白黄配色或大型花篮形态也可能接近慰问花礼。 |
| `R-FLOWER-MEANING-NOT-UNIVERSAL` | global | info | `show_provenance_and_conflict` | 花语不是自然科学常量；同一花材会随地区、颜色、历史时期、宗教和商业传播变化。 |

## 7. 中国传统组合寓意

| 组合 | 寓意 | 机制 | 适用 | 注意 |
|---|---|---|---|---|
| magnolia + crabapple + peony | 玉堂富贵 | 谐音+牡丹传统寓意 | 婚礼、乔迁、事业祝福、正式礼赠 | 必须是组合语义，不能把任一单花自动解释为完整含义。 |
| peony + lotus + chrysanthemum + plum_blossom | 四季平安/四时花卉：春、夏、秋、冬 | 季节代表 | 新年、家居陈设、长久祝福 | 更适用于图案、插花和文化礼赠；鲜切组合可能受花期限制。 |
| plum_blossom + orchid + bamboo + chrysanthemum | 君子品格：高洁、谦逊、坚韧、正直 | 人格比拟 | 教师、文人、事业鼓励、文化礼赠 | 偏人格与文人审美，不是浪漫花语套餐。 |
| pine + bamboo + plum_blossom | 岁寒三友：逆境中的坚贞、长青与友谊 | 自然特性+人格比拟 | 朋友、长辈、事业鼓励 | 松、竹不是花；应作为枝叶/造型元素。 |
| peach_fruit + fingered_citron + pomegranate | 多寿、多福、多子 | 象征+谐音 | 传统婚礼、长辈祝福、家族礼赠 | 生育价值观敏感，不应自动用于所有恋人。 |
| peony + magpie | 富贵喜庆 | 牡丹寓富贵+喜鹊寓喜事 | 婚礼、庆典、乔迁 | 主要是图像/器物纹样语义。 |
| osmanthus + chrysanthemum | 富贵长寿、君子节操 | 谐音+传统花德 | 长辈、重阳、事业祝福 | 浪漫场景不应忽视菊花祭奠风险。 |
| narcissus + lingzhi | 芝仙祝寿/吉祥长寿 | 谐音+长寿象征 | 长辈寿礼、春节 | 传统盆景/纹样语境强于现代花束。 |
| rose:red + rose:white | 团结、结合 | 颜色组合 | 婚礼、关系确认、纪念日 | 中国使用时宜避免做成慰问花圈式造型。 |
| pink flowers + ivory flowers | 温柔、克制、亲密、现代浪漫 | 视觉配色推断 | 暧昧期、七夕、初期恋爱 | 不是传统固定花语；属于设计层推荐规则。 |

## 8. SQLite 查询示例

```sql
-- 查询中国语境下适合浪漫场景、非 avoid 的花语
SELECT flower_zh, color_zh, meaning_zh, romantic_fit, caveat_zh
FROM v_recommendation_claims
WHERE culture_region IN ('CN','global-modern')
  AND romantic_fit IN ('high','medium')
ORDER BY expression_pressure, consensus_level DESC;

-- 查询玫瑰的所有颜色寓意
SELECT flower_zh, color_zh, culture_region, meaning_zh, caveat_zh
FROM v_recommendation_claims
WHERE flower_en='rose';

-- 查询会被规则引擎阻止或降权的情况
SELECT rule_id, region, severity, action, explanation_zh
FROM risk_rules
WHERE enabled=1
ORDER BY CASE severity WHEN 'critical' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END;
```

## 9. JSONL 记录类型

- `source`：来源元数据。
- `color`：颜色词典。
- `flower`：规范花材及学名范围。
- `meaning_claim`：带地区、颜色、传统类型、共识度、证据等级和推荐开关的寓意声明。
- `risk_rule`：可直接交给 Skill 的硬过滤/降权规则。
- `combination_meaning`：中国传统组合、谐音和纹样寓意。

## 10. 数据边界

- 本版优先覆盖中国、日韩文化中高识别度花材，以及现代中国花店常用切花。
- 现代商业花语不是法律或科学标准；数据库用 `culture_region`、`tradition_type`、`consensus_level` 和 `evidence_grade` 明确区分。
- 对未有高权威来源但对产品有用的配色推断，证据标为 C 或无来源，不应向用户表述为“自古以来”。
- 花材安全与寓意是两套系统。数据库仅加入最关键的猫与真百合规则，完整产品应另建宠物毒性表。

## 11. 来源目录

- **S001 · Shanghai Municipal Government** — Learning guide to China’s flower culture  
  https://english.shanghai.gov.cn/en-LearnChinese/20240423/62ae7a47ad7246378335b90abc4a2902.html  
  权威等级：A；用途：中国送花禁忌及红、粉、黄、白色语义。
- **S002 · 故宫博物院** — “国色天香——紫禁城里赏牡丹”故宫菏泽牡丹展  
  https://www.dpm.org.cn/show/249163.html  
  权威等级：A；用途：牡丹：雍容、富贵、吉祥、繁荣。
- **S003 · 故宫博物院** — 青花缠枝莲瓶  
  https://www.dpm.org.cn/collection/ceramic/227703.html  
  权威等级：A；用途：莲：清正廉洁（谐音与纹样语境）。
- **S004 · 故宫博物院** — 故宫博物院藏菊花题材文物特展  
  https://www.dpm.org.cn/show/225481.html  
  权威等级：A；用途：菊：长寿、傲霜、花中君子。
- **S005 · 故宫博物院** — 罗聘人物山水册  
  https://m-minghuaji.dpm.org.cn/paint/detail?id=f3035b7ffc2347899b0ccdfde2dbc12b&topicType=12  
  权威等级：A；用途：梅：凌寒独放、坚守不屈、冰清玉洁。
- **S006 · 故宫博物院** — 玉堂富贵  
  https://www.dpm.org.cn/lemmas/242821.html  
  权威等级：A；用途：玉兰+海棠+牡丹组合：玉堂富贵。
- **S007 · ChinaCulture.org** — Birds in four seasons—Chinese flower-and-bird paintings  
  https://en.chinaculture.org/classics/2014-09/17/content_563902.htm  
  权威等级：A；用途：梅兰竹菊四君子：高尚、谦逊、正直等人格象征。
- **S008 · The Metropolitan Museum of Art** — Korean Munbangdo Paintings  
  https://www.metmuseum.org/essays/korean-chaekgeori-paintings  
  权威等级：A；用途：韩国语境：牡丹财富、莲纯洁与重生、水仙长寿、梅坚忍。
- **S009 · Government of Japan** — 春を告げる花―日本人が愛した梅文様の世界  
  https://www.gov-online.go.jp/hlj/ja/january_2026/january_2026-04.html  
  权威等级：A；用途：日本梅纹样：季节、美意識、信仰与早春。
- **S010 · Musubi Kiln** — Seasonal Japanese Flowers and Their Meanings  
  https://musubikiln.com/blogs/journal/seasonal-japanese-flowers-and-their-meanings  
  权威等级：B；用途：日本花卉文化整理：樱、菊、桔梗、抚子、梅、椿、莲、菖蒲等。
- **S011 · Interflora UK** — Flower Meanings: Guide to Floriography & Symbolism  
  https://www.interflora.co.uk/blog/flower-guides/flower-meanings  
  权威等级：B；用途：现代花店行业常用花语、颜色和场合。
- **S012 · Royal Horticultural Society** — Literacy focus: Flowers as symbols  
  https://www.rhs.org.uk/education-learning/school-gardening/resources/curriculum-linked/the-meaning-of-flowers  
  权威等级：B；用途：传统西方花语及玫瑰颜色意义。
- **S013 · Teleflora** — Meaning & Symbolism of Flower Colors  
  https://www.teleflora.com/floral-facts/flower-color-meaning  
  权威等级：B；用途：现代花礼总体颜色语义。
- **S014 · Teleflora** — Rose Flower Meaning & Symbolism  
  https://www.teleflora.com/meaning-of-flowers/rose  
  权威等级：B；用途：玫瑰不同颜色的现代通行花语。
- **S015 · Teleflora** — Orchid Flower Meaning & Symbolism  
  https://www.teleflora.com/meaning-of-flowers/orchid  
  权威等级：B；用途：兰花：爱、奢华、美、力量；粉色兰花纯粹爱意。
- **S016 · ASPCA** — Do You Know Which Flowers and Plants Are Toxic to Pets?  
  https://www.aspca.org/news/do-you-know-which-flowers-and-plants-are-toxic-pets-our-experts-explain  
  权威等级：A；用途：真百合属与萱草属对猫的严重毒性；安全规则。
- **S017 · Shanghai Municipal Government** — Eight things you may not know about Clear and Bright  
  https://english.shanghai.gov.cn/en-LearnChinese/20250403/a487a8e438384e29af4b49a6d272d7cb.html  
  权威等级：A；用途：中国清明祭扫常用白、黄菊。
- **S018 · ChinaCulture.org** — Chrysanthemum: The symbol of vitality in Chinese culture  
  https://en.chinaculture.org/2017-10/18/content_1089190_2.htm  
  权威等级：A；用途：菊：隐逸、生命力、坚韧。
- **S019 · 故宫博物院** — 浅绿色缎绣博古花卉纹袷袍  
  https://www.dpm.org.cn/collection/embroider/228697.html  
  权威等级：A；用途：桂花：“桂/贵”谐音，富贵；折桂表示科举及第。
- **S020 · 故宫博物院** — 剔红石榴花纹圆盘  
  https://www.dpm.org.cn/collection/lacquerware/232901.html  
  权威等级：A；用途：石榴及石榴花：多子、多福的吉祥图案。
- **S021 · 故宫博物院** — 万紫千红—中国古人的花木情缘  
  https://www.dpm.org.cn/subject_newyear/wanziqianhong.html  
  权威等级：A；用途：桃花：春意、驻颜长寿、世外桃源；水仙吉祥。
- **S022 · 故宫博物院** — 黄地五彩花六寸见圆小盒图样  
  https://www.dpm.org.cn/ancient/special/180986.html  
  权威等级：A；用途：菊梅高洁，芍药与石榴柔美及多子多福。
- **S023 · 故宫博物院** — 牡丹兰桂花葫芦形瓶图样  
  https://www.dpm.org.cn/ancient/special/165754.html  
  权威等级：A；用途：牡丹富贵；兰（荪/孙）可用于子孙绵长组合。
- **S024 · 故宫博物院** — 王穀祥花卉图轴  
  https://www.dpm.org.cn/collection/paint/231815.html  
  权威等级：A；用途：桂花用于“折桂”祝贺科举成功。
- **S025 · 故宫博物院** — 香色缎绣云金龙纹袷袍  
  https://www.dpm.org.cn/collection/embroider/228698.html  
  权威等级：A；用途：玉堂富贵、灵仙祝寿、福寿三多、岁寒三友等组合。
- **S026 · 故宫博物院** — 釉里红三果纹梅瓶  
  https://www.dpm.org.cn/collection/ceramic/227081.html  
  权威等级：A；用途：桃长寿、佛手福、石榴多子，合为“三多”。
- **S027 · 故宫博物院** — 牡丹花双耳衔环花瓶图样  
  https://www.dpm.org.cn/ancient/special/180531.html  
  权威等级：A；用途：牡丹富贵；与喜鹊组合为富贵喜庆。
- **S028 · 故宫博物院** — 青花花卉纹执壶  
  https://www.dpm.org.cn/collection/ceramic/226776.html  
  权威等级：A；用途：莲花为佛花；梅兰竹菊四君子。
- **S029 · 故宫博物院** — 吕纪桂菊山禽图轴  
  https://www.dpm.org.cn/collection/paint/234569.html  
  权威等级：A；用途：桂花、秋菊组合可寓富贵长寿与君子节操。
- **S030 · ChinaCulture.org** — Chinese Bamboo Culture  
  https://en.chinaculture.org/2011-01/04/content_410642.htm  
  权威等级：A；用途：竹：坚毅、正直、谦逊、贞洁；长久友谊。
- **S031 · Teleflora** — Meanings of Traditional Funeral & Sympathy Flowers  
  https://www.teleflora.com/funeral-sympathy-collection/funeral-flowers-meaning  
  权威等级：B；用途：西方慰问/葬礼中百合、康乃馨等通行语义。
- **S032 · FTD** — 20 of the Most Romantic Flowers For Your Love  
  https://www.ftd.com/blog/romantic-flowers  
  权威等级：B；用途：郁金香“完美的爱”等现代浪漫语义。
- **S033 · FTD** — Meaning of Gifting Flowers in Every Culture  
  https://www.ftd.com/blog/the-meaning-of-gifting-flowers-in-every-culture  
  权威等级：C；用途：日本送花概览；仅作低权重交叉验证。