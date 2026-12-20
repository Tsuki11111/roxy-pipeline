请为下面这期视频制定全片视觉规划。你只输出 JSON 对象，不写 TSX，不要 Markdown。

## 剧集上下文

标题：$title
主题：$topic
文章摘要：$summary
大纲：
$outline

## 镜头列表（共 $shot_count 个，按 seq 升序；必须全部覆盖；含逐句台词 lines、line_count、角色位置）

$shots_json

## 可用构图模式目录（pattern 只能从这里选；含每个模式的构图骨架 layout_skeleton）

$patterns_json

## 上一次规划失败原因（首次为「无」）

$error_feedback

请严格按系统提示的 JSON 结构输出：
- 覆盖全部 $shot_count 个镜头，每个 seq 恰好一次；
- 每个镜头都写完整的 `layout`（primary / secondary / annotation / text_hierarchy）和逐句 `motion_beats`（line 1..line_count 每句一条，写明 action 与 transition，且尽量变化切换方式）；
- 母题 id 与引用保持一致；
- 不要输出解释文字或 Markdown 代码块。
