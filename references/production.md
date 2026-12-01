# 工程、渲染与交付

## 位置与依赖

`SKILL_DIR` 指此技能所在目录，不能假定当前工作目录就是技能目录。先读 `local-profile.json`，运行环境检查：

```powershell
python '<SKILL_DIR>/scripts/film_tool.py' doctor
```

运行环境需有 Python、Pillow、Playwright、Chrome、ffmpeg/ffprobe。`doctor` 不安装软件，也不验证 Chrome 是否能启动；实际 review/render 才会验证。首次使用时配置 references/local-profile.json（尤其是 music），也可在初始化时用 --music 指定配乐；ffmpeg/ffprobe 的配置路径缺失时也会查 PATH。技能提供字体与其开放许可，不依赖旧技能目录。原配乐仅保存本地路径，不随包复制；读不到时先找用户已有授权文件，确实缺失则说明，不自行换歌。

## 先写时间轴

在工作目录写 `plan.json`，然后建立一个新的独立工程目录。时长由段落内容决定，默认约120–180秒；以下只是结构示例，不是成片模板：

```json
{
  "title": "概念名称",
  "field": "自行判断的领域",
  "thesis": "一句话核心论点",
  "fps": 30,
  "description": "适合发布的作品描述",
  "facts": [
    {"claim": "需核实的事实", "source": "原著或研究", "url": "可核对的原始来源", "scope": "条件与边界"}
  ],
  "segments": [
    {"id": "opening", "start": 0, "end": 7, "kind": "scene", "caption": "先让观众遇到一个具体问题。", "action": "写清具体物体以及发生的动作", "meaning": "观众先作判断"},
    {"id": "name", "start": 7, "end": 11, "kind": "card", "text": ["概念名称", "一个能让人明白的问题"], "action": "主体字命名", "meaning": "为刚才的问题命名"}
  ]
}
```

继续按讲解补齐中段与收束，不把这两段直接当完整视频。每段有唯一 `id`、连续不重叠的 `start/end`、`kind`、具体 `action` 和 `meaning`；切点与帧对齐。`scene` 需要一句 `caption`；`card/credits` 需要 `text` 数组。可用 `caption_start/caption_end` 指定本镜局部字幕时段；默认进镜0.25秒后出现，结束前1秒消失。解释复杂就给足阅读时间。

```powershell
& '<PYTHON>' '<SKILL_DIR>/scripts/film_tool.py' init '<PROJECT>' --plan '<PLAN_JSON>'
```

生成 `plan.json/plan.js`、`storyboard.md`、讲解稿、`facts.json`、SRT、作品描述、字体与绘图文件。**空的 `scenes.js` 故意不能渲染**，防止把只含文字的骨架交成片。

若修改时间轴、字幕或事实表，运行 `sync`，它会重建分镜与字幕等附属文件，不覆盖 `scenes.js`：

```powershell
& '<PYTHON>' '<SKILL_DIR>/scripts/film_tool.py' sync '<PROJECT>'
```

改配乐用 `music <PROJECT> --music <PATH>`，重算低频律动包络；原曲不足片长会报错，应准备经授权且连续的配乐版本，不能无声截断或悄悄换歌。

## 新写场景

在工程 `scenes.js` 注册与每段 `id` 对应的函数：

```javascript
window.SCENES = {
  opening(c, u, t, segment) {
    // u：本镜秒数；t：全片秒数。根据 storyboard.md 新写这一镜。
    // A：材质/基本绘图/字幕；B2：书、台灯等；R：人物、道具与布局；P：附加实物。
  }
};
```

函数应是时间的纯函数，不依赖上一次播放到了哪里。使用固定种子的随机过程，实际计算示意数值。可复用基础材质和画物体的方法；每条的事件、空间关系、视角和过程都要新设计。卡片只承担需要文字的部分。

基础库在 `assets/canvas/`：`A` 提供 `p/mix/layer/text/rect/line/path/sphere/box/clock/caption/energy` 等；`R` 提供 `at/person/hand/sheet/screen/calendar/arrow/check/phase` 等；`P` 提供 `box/screwdriver/bread/fish/dumpling/nail/car/bridge/lamp` 等。先查看实际函数参数再调用，不凭函数名臆测。新概念需要新道具就绘制新道具，不以现有物件反过来限制脚本。

默认运行时已经统一绘制背景、无黑条字幕和独立主体字；场景区裁切以保护字幕区域，字体就绪后才允许捕获。这里的快速进入淡化不等于完整镜头设计；物体的移动、接触、分组、遮挡、推拉和前后对照仍需在场景中实现。显式改比例/外观时可更改工程布局与验证条件，不能只拉伸默认横屏画面。

## 真正看图

```powershell
& '<PYTHON>' '<SKILL_DIR>/scripts/film_tool.py' review '<PROJECT>' --tag round1
& '<PYTHON>' '<SKILL_DIR>/scripts/film_tool.py' review '<PROJECT>' --motion 18 23 --tag assembly
& '<PYTHON>' '<SKILL_DIR>/scripts/film_tool.py' review '<PROJECT>' --times 2 8 16 29 --tag round2
```

默认每段取中间一帧，保存原分辨率截图与拼图；`--motion` 在一段动作内取8帧。**用图像工具打开拼图和关键原尺寸图**，检查物件辨认、字与物是否重叠、字幕可读、动作是否真发生。脚本还检查重复 seek 的一致性、浏览器截图与 Canvas 是否一致；这些技术检查不能替代视觉判断。

先做开头约30秒的 MP4 预览，再铺全片。用户已要求直接做时，输出预览后继续，不等待额外确认：

```powershell
& '<PYTHON>' '<SKILL_DIR>/scripts/film_tool.py' render '<PROJECT>' --end 30 --name head
& '<PYTHON>' '<SKILL_DIR>/scripts/film_tool.py' render '<PROJECT>' --name final --jobs 3
```

短于30秒的预览用实际片长。渲染以约30秒分段，最多3路捕获，使用现有 Chrome 和 ffmpeg；哈希缓存覆盖脚本、时间轴与素材，改画面就会重新导出。原曲按同一全片时间轴连续合入，只做首尾淡入淡出，音乐包络驱动画面律动。不要在每镜合一次音乐，否则容易制造切点与静音。

## 最终检查与交付

`render` 自动检查宽高、帧率、时长、帧数、音轨，并完整解码；按原曲与导出音轨的四分之一秒音量比核查额外音量凹陷。它不自动判断所有画面的美观，也不声称完整审看。

- 在 `review/` 记录两轮实际发现与修正、最终关键帧/动作检查；没有发现问题不编造问题。
- 对数学模型、实测数据与推导独立复核，不能只检查编码成功。
- 再查看成片抽出的代表帧，注意字幕尾帧和转场；如实时播放过一段，写明范围。
- 最终交付 `renders/final.mp4`、SRT、封面、作品描述、分镜和事实依据；实际路径链接到用户可打开的文件。
- 批量先检查既有主题，分别生成、分别验收、逐条输出，最后制作本地播放目录与ZIP。工具默认是一条工程，批量编排由当前任务决定，不固定20条。

缺依赖时先说明具体缺什么，用本机已授权环境处理；不要为渲染额外装无关软件、关闭安全功能或隐藏失败。执行浏览器所需的工具权限按当前环境处理，不把它写成每次都要用户审批脚本的流程。
