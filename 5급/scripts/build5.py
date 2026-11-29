# -*- coding: utf-8 -*-
"""HSK 3.0 level-5 set 01 booklet and answer key."""
import json, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    Image as RLImage, KeepTogether, ListFlowable, Flowable,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'
CONTENT = Path(__file__).with_name('content5')
ASSET = OUT / 'assets'
PANEL = ASSET / 'panels'
OUT.mkdir(exist_ok=True)
CONTENT.mkdir(exist_ok=True)
ASSET.mkdir(exist_ok=True)

CN, KR, LAT = 'SimHei', 'Malgun', 'Arial'
pdfmetrics.registerFont(TTFont(CN, 'C:/Windows/Fonts/simhei.ttf'))
pdfmetrics.registerFont(TTFont(KR, 'C:/Windows/Fonts/malgun.ttf'))
pdfmetrics.registerFont(TTFont(LAT, 'C:/Windows/Fonts/arial.ttf'))

PAGE_W, PAGE_H = A4
INNER_W = PAGE_W - 110  # 55+55 margins

SET_NO = 1
CN_ORD = {1: '第一', 2: '第二', 3: '第三', 4: '第四', 5: '第五',
          6: '第六', 7: '第七', 8: '第八', 9: '第九', 10: '第十'}


def set_paths(n):
    """Per-set panel folder; set 01 also accepts the original flat names."""
    folder = PANEL / f'set{n:02d}'
    if n == 1 and not (folder / 'w71-1.jpg').exists():
        folder = PANEL
    return folder, ASSET / f'set{n:02d}'


def apply_data(data):
    global listen, fill, orders, reading, writing, oral, SET_NO
    SET_NO = int(data['set'])
    listen = data['listening']
    fill = data['reading_fill']
    orders = data['reading_order']
    reading = data['reading']
    writing = data['writing']
    oral = data['oral']



def Q(n, answer, question, options, transcript='', scope=''):
    return {'number': n, 'answer': answer, 'question': question,
            'options': options, 'transcript': transcript, 'scope': scope or str(n)}


listen = []
short = [
    ('女：会议室的投影仪又没反应了，一会儿客户就要进来，我有点着急。男：别急，我刚换过连接线，还是没有画面的话，重新启动试试。女：那要是还不行呢？要不要先换一台电脑？男：先重启设备吧，通常这样就好了，实在不行我再联系技术部门。女：好，那我先按你说的做，客户进来之前尽量把画面恢复。',
     '男的建议怎么做？', ['换一台电脑', '重新启动设备', '推迟会议', '联系客户'], 'B'),
    ('男：这件外套颜色不错，就是袖子有点儿长，穿着不太合适。女：没关系，我们可以免费修改，您明天下午或者后天下午来取都可以。男：那要加钱吗？还是直接换成别的颜色更简单？女：不用加钱，按您现在的尺寸改袖子就行，后天下午来取吧。男：那我就后天下午过来，谢谢你。女：不客气，到时候直接到服务台就行。',
     '女的表示可以提供什么服务？', ['免费修改', '送货上门', '退还差价', '更换颜色'], 'A'),
    ('女：你不是坐地铁来吗？怎么迟到了？会议都开始十分钟了。男：我是坐地铁出发的，可是站里突然临时检修，车在中途停了很久。女：那你后来怎么来的？是不是又遇到堵车了？男：我只好出站换公交车，多花了不少时间，才刚刚赶到。女：下次要是再遇到检修，提前发个消息，我们也好知道。男：好，我下次一定先告诉你。',
     '男的为什么迟到？', ['忘了时间', '地铁临时检修', '公交车堵车', '走错了车站'], 'B'),
    ('男：听说你申请去西安交流半年，现在进行到哪一步了？女：是的，申请表和推荐信都交了，学校说这周会审查材料。男：那你是不是已经准备办理退学，或者先去那边参观一下？女：还没有那么快，我现在只能等待学校通知，通过以后再准备行程。男：那这段时间你就先等消息，别着急办其他手续。女：嗯，我想也是，先把通知等来再打算。',
     '女的目前在做什么？', ['准备材料', '等待通知', '办理退学', '参观学校'], 'B'),
    ('女：这篇报道的数据是哪一年的？我看表格和正文好像不太一致。男：表格里确实还是去年的统计，不过正文已经更新到今年六月。女：那是不是六月才发表的？还是根本没有新数据？男：不是，文章早就写了，只是正文在发表前又补充了最新情况。女：那就清楚了，我引用的时候会注明数据时间。男：对，这样读者就不会混淆。',
     '关于这篇报道，可以知道什么？', ['没有数据', '正文已更新', '表格是今年的', '六月才发表'], 'B'),
    ('男：周末一起去爬山吧，最近天气看起来不错。女：我刚看了天气预报，说会有大风，山上可能不安全。男：那去公园或者电影院也可以，你更想去哪？女：我想了想，不如改去科技馆，室内活动比较稳妥，还能学到东西。男：也行，科技馆最近还有新展览，我们上午过去吧。女：好，那我来买票，你负责看开放时间。',
     '女的建议去哪里？', ['公园', '电影院', '科技馆', '体育场'], 'C'),
    ('女：您订的书到了，要给您寄到家里吗？也可以请人代取。男：不用寄，我家离店不远，我下班后顺路来拿就行。女：那我给您留到周末？还是今天晚上之前来比较好？男：今晚我路过，直接自取吧，省得再麻烦店员邮寄。女：好的，我给您留在前台，晚上七点前都在。男：没问题，我六点半左右到。',
     '男的打算怎么取书？', ['让人代取', '下班后自取', '请店员邮寄', '周末再买'], 'B'),
    ('男：这盆花最近叶子发黄，是不是缺水了？我每天都浇一点儿。女：我摸了摸，土还很湿，应该不是水的问题。男：会不会是温度太高，或者盆太小、土壤不够？女：更可能是阳光太少，你把它搬到窗边试试，过几天也许就会好转。男：窗边是不是靠南的那一侧更好？女：对，光线更稳定，别再天天浇那么多水了。',
     '女的认为花怎么了？', ['水浇多了', '缺少阳光', '温度太高', '土壤太少'], 'B'),
    ('女：你的演讲稿写完了吗？明天就要交初稿了。男：主要内容差不多写完了，例子也选好了，就是开头还是太长。女：那要不要先改标题，或者把结尾再补充几句？男：标题和结尾暂时不用动，我还得把开头再缩短一点儿，这样听起来更清楚。女：那你今晚改开头，我帮你看一遍是否顺口。男：好，我改完发给你。',
     '男的还要修改什么？', ['标题', '结尾', '开头', '例子'], 'C'),
    ('男：您要的药一天吃几次？需要空腹吃吗？女：医生说饭后两次，不要空腹服用。男：那必须长期吃吗？晚上睡前再加一次行不行？女：先按这个剂量，如果胃不舒服就先停用，再去问医生，不必自己加次数。男：明白了，我先按饭后两次准备。女：包装盒上的说明也要再看一眼，有不清楚的再来问。',
     '关于这种药，可以知道什么？', ['空腹服用', '每天两次', '必须长期吃', '睡前服用'], 'B'),
]
for i, (d, q, o, a) in enumerate(short, 1):
    listen.append(Q(i, a, q, o, d))

groups = [
    (11, 12,
     '女：这份社区调查你看了吗？回收率比上个月高了不少。男：看了。年轻人最关心公共交通，希望增加班次；老年人更希望增加休息座椅。女：可是报告现在只写了平均结果，读起来像所有人都在要同一件事。男：对，这样容易让人误会。不同年龄的需求其实差得很明显。女：那报告不能只写平均结果，应该把不同年龄的需求分开说明。男：同意，我再补一张比较表，把两组最关心的问题对照着列出来。女：好，那样讨论会的时候也更好解释。男：比较表我今天下班前做出来。女：谢谢，有了对照会清楚很多。',
     [('调查结果显示，年轻人最关心什么？', ['公共交通', '休息座椅', '医疗服务', '文化活动'], 'A'),
      ('男的接下来会做什么？', ['重新调查', '补充比较表', '删除平均结果', '访问老年人'], 'B')]),
    (13, 14,
     '男：你设计的海报很醒目，颜色和图片我都喜欢，不过活动地点的字太小。女：我担心字太多，画面显得拥挤，所以才把地点放在了角落里。男：地点是最重要的信息之一，现在不放大的话，路上的人很难看清。女：那要是把上面那段重复的介绍删掉，是不是就能腾出地方？男：可以删掉那段重复的介绍，把地点放大，时间也可以再清楚一点。女：好，我今晚先改一版，明早发给你确认。男：改完后把地点放在中间偏上，会更明显。女：好，我按这个位置调整。',
     [('男的认为海报有什么问题？', ['颜色太暗', '地点不明显', '图片太多', '时间写错了'], 'B'),
      ('女的什么时候发修改稿？', ['今晚', '明早', '明晚', '后天'], 'B')]),
    (15, 16,
     '女：陈老师，实验室下周开放吗？我们想去做第一次实验。男：周一要做设备检查，所以那天不能进。周二起正常开放。女：我们都是第一次来，需要提前准备什么吗？男：必须先参加安全培训，没有培训记录的同学不能单独操作。女：培训可以全部在线完成吗？我们这周课比较多。男：理论部分可以在线看完，实际操作还是要到现场，由老师带着做一遍。女：那我们先把理论部分学完，争取周二一起去做操作。男：可以，记得提前在系统里预约。',
     [('实验室什么时候正常开放？', ['周一', '周二', '周三', '周末'], 'B'),
      ('关于安全培训，可以知道什么？', ['全部在线完成', '只培训新老师', '实际操作在现场', '检查后不用参加'], 'C')]),
    (17, 19,
     '男：我想报名城市志愿讲解员，需要什么条件？我对本地历史挺感兴趣的。女：每周至少服务四小时，还要熟悉本地历史，并且能用普通话为游客介绍。男：时间上我可以安排，不过培训是不是必须参加？女：是的，下周六有一次培训和测试，通过以后才能上岗。男：我周六上午有课，下午能参加吗？会不会来不及？女：培训从一点到四点，正好可以。你上午上完课再过来就行。男：那测试通过后，什么时候开始安排服务？女：一般是下个月开始排班，这个月先熟悉讲解稿。男：讲解稿可以提前发给我吗？我想先熟悉内容。女：可以，培训结束后我会把电子版发给大家。',
     [('志愿讲解员每周至少服务多久？', ['两小时', '三小时', '四小时', '六小时'], 'C'),
      ('培训什么时候举行？', ['周五上午', '周六上午', '周六下午', '周日下午'], 'C'),
      ('男的通过测试后什么时候开始服务？', ['本周', '下周', '下个月', '明年'], 'C')]),
]
for s, e, t, rows in groups:
    for j, (q, o, a) in enumerate(rows, s):
        listen.append(Q(j, a, q, o, t if j == s else '', f'{s}-{e}'))

passages = [
    (20, 21,
     '各位参观者，请注意。市图书馆的古地图展将在十分钟后开始。展览位于三楼东厅，参观时间约四十分钟，建议大家提前排队入场。为保护展品，厅内不能使用闪光灯，也不能携带饮料和食品，背包可以寄存在一楼。如果您需要讲解，入口处可以免费领取导览手册，还可以收听简要介绍。请跟我从右侧楼梯上楼，注意脚下安全。开馆期间，工作人员会在出口处协助大家有序离开，如需帮助可以随时向工作人员询问。参观结束后，还可以在一楼大厅休息片刻。',
     [('展览在哪里举行？', ['一楼大厅', '二楼西厅', '三楼东厅', '四楼南厅'], 'C'),
      ('参观者可以免费领取什么？', ['纪念邮票', '导览手册', '地图复制品', '饮料'], 'B')]),
    (22, 23,
     '很多人以为记笔记就是把听到的内容全部写下来，字越多似乎就记得越牢。其实，有效的笔记更重视信息之间的关系，而不是追求表面的完整。可以先记录关键词，再用箭头或简单图形表示原因、结果和对比，这样课后复习时更容易抓住重点。如果只是不停地抄句子，思路反而会被打断。课后尽快整理一遍，把不清楚的地方补上，比单纯增加字数更能帮助理解，也更节省以后的复习时间。很多人会把整理工作拖到很久以后，结果当时的想法已经记不清了。因此，养成听完就整理的习惯，比事后拼命补充效果更好。',
     [('有效的笔记更重视什么？', ['字写得漂亮', '信息的关系', '记录的速度', '纸张的大小'], 'B'),
      ('作者建议课后怎么做？', ['马上整理笔记', '重听所有内容', '增加笔记字数', '更换记录工具'], 'A')]),
    (24, 26,
     '一位面包师每天清晨都会把当天第一批面包放在门口的小架子上，供夜班结束的人免费取用。起初只有附近的清洁工知道这件事，大家默默拿走一个面包，有时会留下一张谢谢的纸条。后来护士和司机也常来，架子上的面包常常不到七点就被拿完。有人建议他拍视频宣传，说这样能吸引更多顾客，他却拒绝了。他说，做这件事不是为了吸引顾客，也不是为了扩大店铺的名声，而是因为自己年轻时曾在陌生城市得到过路人的帮助。他希望这份温暖可以继续留在清晨的街上，而不必变成一种展示。第二天清晨，他依然会准时把面包放好，然后回到店里开始一天的工作。路过的人渐渐习惯了这份安静的善意，却很少再问起他的名字。',
     [('面包放在哪里？', ['收银台旁', '门口架子上', '医院大厅', '车站入口'], 'B'),
      ('面包师为什么拒绝拍视频？', ['担心影响工作', '不愿吸引顾客', '不会使用手机', '需要得到许可'], 'B'),
      ('面包师年轻时有什么经历？', ['做过夜班司机', '接受过陌生人帮助', '开过一家医院', '参加过拍摄'], 'B')]),
    (27, 29,
     '研究人员观察到，城市里的鸟有时会用塑料线、纸条、包装袋等材料筑巢。这说明它们能够利用周围资源，适应变化很快的环境，但同时也带来危险：细线可能缠住幼鸟的脚，甚至影响它们学飞。有些巢看起来很巧妙，其实并不安全。因此，一些公园在春季会专门清理容易缠绕的垃圾，同时保留安全的树枝、落叶和干草，给鸟类提供更合适的材料。工作人员还提醒游客不要把风筝线和网袋留在草地上。这样既保护了城市中的鸟，也不必把它们完全赶走。有的学校还会在春游前向学生介绍这些注意事项，让更多人知道，保护鸟类不一定要靠近它们，先减少危险物品，就是一种帮助。',
     [('城市里的鸟会利用什么筑巢？', ['只有树叶', '周围多种材料', '人造鸟笼', '水中的石头'], 'B'),
      ('细线可能带来什么危险？', ['污染食物', '吓走成鸟', '缠住幼鸟', '弄坏树木'], 'C'),
      ('公园春季会怎么做？', ['拆除所有鸟巢', '清理危险垃圾', '停止游客进入', '砍掉干草'], 'B')]),
    (30, 32,
     '一家小剧场过去只在周末演出，观众大多是附近居民，座位常常还坐不满。为了让更多人了解这些作品，去年剧场开始邀请演员在演出后与观众交流，并把部分排练过程放到网上，让人们看到一出戏是怎样一点点完成的。半年后，外地观众明显增加，年轻观众也更愿意提前订票，有的人还会在交流环节提问。负责人认为，观众不仅想看最后呈现的结果，也想了解作品怎样完成，以及演员为什么做出那些选择。剧场虽然还不大，但因为打开了创作过程，和观众的距离反而更近了。接下来，剧场还打算把部分交流环节做成文字记录，方便没能到场的人了解当天的讨论。不过负责人强调，这些记录只是补充，不能代替现场观看和交流。',
     [('小剧场过去什么时候演出？', ['每天晚上', '工作日上午', '只在周末', '每月一次'], 'C'),
      ('半年后有什么变化？', ['演员减少', '外地观众增加', '票价降低', '演出取消'], 'B'),
      ('负责人认为观众还想了解什么？', ['演员收入', '剧场历史', '作品完成过程', '附近交通'], 'C')]),
    (33, 35,
     '整理旧物时，我在箱子底层发现一本中学时代的日记。封面已经有些褪色，里面记录的许多烦恼，例如考试失利、和朋友误会，现在看来并不严重，但当时的我却觉得难以解决，几乎写满了整页的不安。我没有嘲笑过去的自己，反而感谢那个认真生活的少年，因为他没有放弃，才让今天的我变得更从容。合上日记，我想，成长不是把过去全部忘记，也不是假装那些情绪不重要，而是能用更宽的眼光理解过去，并从中看见自己是怎样一步步走过来的。我把日记重新放回箱子里，没有丢掉，也没有急着给别人看。对我来说，它更像一位老朋友，提醒我曾经怎样努力地走过那些普通却认真的日子。',
     [('作者在哪里发现日记？', ['搬家途中', '整理旧物时', '学校图书馆', '朋友家里'], 'B'),
      ('作者怎样看待过去的自己？', ['感到可笑', '十分后悔', '表示感谢', '完全陌生'], 'C'),
      ('日记使作者明白什么？', ['烦恼都很严重', '成长需要理解过去', '少年不该写日记', '旧物应该丢掉'], 'B')]),
]
for s, e, t, rows in passages:
    for j, (q, o, a) in enumerate(rows, s):
        listen.append(Q(j, a, q, o, t if j == s else '', f'{s}-{e}'))

fill = [
    {'scope': '36-38', 'passage': '社区新开的“共享厨房”给不会做饭的年轻人提供了一个交流空间。参加者先一起购买食材，再由有经验的人___36___大家完成菜品。负责人说，这里不追求复杂的技巧，更___37___彼此合作的过程。活动结束后，大家还会把多余的饭菜送给附近需要帮助的老人，这种做法受到了居民的___38___。',
     'items': [Q(36, 'C', '', ['批评', '限制', '指导', '怀疑']), Q(37, 'A', '', ['重视', '取消', '承认', '拒绝']), Q(38, 'D', '', ['压力', '命令', '误会', '欢迎'])]},
    {'scope': '39-41', 'passage': '在沙漠地区修路，最困难的不只是高温。流动的沙丘会不断改变位置，甚至把刚修好的路面盖住。工程人员在道路两边种植耐旱植物，并设置方格状的草障。它们能___39___风速，使沙粒逐渐停下来。几年后，部分区域形成了稳定的绿色带，既保护了道路，也为小动物___40___了栖息地。这项工程说明，建设活动只有尊重自然规律，才能获得___41___的效果。',
     'items': [Q(39, 'B', '', ['提高', '降低', '计算', '适应']), Q(40, 'C', '', ['浪费', '讨论', '提供', '拒绝']), Q(41, 'A', '', ['持久', '偶然', '普通', '相反'])]},
    {'scope': '42-45', 'passage': '一家博物馆把修复文物的工作室搬到透明玻璃后面，观众可以看到修复师如何清理、记录和补全器物。这个变化并不是为了把工作变成表演，而是希望公众___42___文物保护的复杂性。修复师有时一天只能处理很小的一块，任何决定都要有充分依据。观众看过以后，往往不再只关心文物是否“像新的”，而会___43___它所保留的历史信息。博物馆还安排修复师定期回答问题，使专业知识变得更容易___44___。这种开放方式也提醒人们：保护文化遗产并非少数人的责任，而需要社会共同___45___。',
     'items': [Q(42, 'B', '', ['忽略', '理解', '创造', '代替']), Q(43, 'D', '', ['隐藏', '改变', '丢失', '珍惜']), Q(44, 'A', '', ['接近', '反对', '移动', '分散']), Q(45, 'C', '', ['竞争', '判断', '参与', '原谅'])]},
]

orders = [
    {'scope': '46-50', 'paras': {'A': '选课系统开放后，学生可以根据兴趣和毕业要求提交申请。', 'B': '如果课程人数已满，系统会暂时把申请者放入候补名单。', 'C': '新学期选课前，学院会公布课程介绍和教学计划。', 'D': '因此，学生应及时查看通知，并准备其他可选课程。', 'E': '有人退出时，候补名单中的学生会按顺序获得名额。'}, 'order': 'C A B E D'},
    {'scope': '51-55', 'paras': {'A': '工作人员先根据照片和记录判断树木过去的生长状况。', 'B': '经过连续观察，他们发现问题来自施工后土壤过于紧密。', 'C': '去年春天，广场上的几棵老树突然出现大量黄叶。', 'D': '随后，园林部门改善了土壤通气条件，并减少地面压力。', 'E': '到了今年夏天，树冠重新长出了健康的新叶。'}, 'order': 'C A B D E'},
]

reading = [
    {'scope': '56-58', 'title': '把安静还给清晨', 'passage': '周阿姨住的小区每天清晨都有鸟叫。有人觉得吵，建议修剪所有高树。物业没有立刻行动，而是请来鸟类志愿者调查。调查发现，声音主要来自迁徙途中短暂停留的鸟，通常只持续几周。物业于是调整清洁时间，提醒住户关窗，并保留树木。一个月后，鸟群继续北飞，清晨恢复安静。这个处理方式让居民看到，面对暂时的不便，了解原因往往比立即改变环境更重要。',
     'items': [Q(56, 'B', '居民最初建议怎么做？', ['赶走志愿者', '修剪所有高树', '推迟清洁时间', '安装更多窗户']), Q(57, 'C', '鸟叫为什么只是暂时的？', ['树木很快被砍', '天气马上变冷', '鸟群正在迁徙', '居民不再关心']), Q(58, 'D', '这个故事主要说明什么？', ['环境不能改变', '鸟类总会制造麻烦', '物业应听从多数人', '处理问题前应了解原因'])]},
    {'scope': '59-62', 'title': '慢一点的电梯', 'passage': '某写字楼更新电梯后，员工发现电梯关门速度变慢了。技术人员解释，新系统会在门口检测到动作时多等待两秒，这对推婴儿车、使用轮椅或搬运物品的人更安全。起初，有人抱怨浪费时间。管理方统计后发现，每位员工一天平均只多等十几秒，而夹伤事故明显减少。于是，他们没有恢复原来的速度，而是在高峰时段增加一部电梯运行。效率不只是“更快”，还包括让不同的人都能安全、顺利地使用服务。',
     'items': [Q(59, 'A', '电梯为什么关门变慢？', ['安全系统会多等待', '电梯经常发生故障', '员工故意设置', '楼层数量增加']), Q(60, 'C', '统计结果是什么？', ['等待时间增加很多', '事故数量不变', '事故明显减少', '员工不再乘电梯']), Q(61, 'B', '管理方如何应对高峰？', ['恢复原速度', '增加运行电梯', '关闭部分楼层', '禁止搬运物品']), Q(62, 'D', '本文对效率的理解是什么？', ['只看完成速度', '尽量减少设备', '让多数人满意', '兼顾速度与安全使用'])]},
    {'scope': '63-66', 'title': '一封没有寄出的信', 'passage': '大学毕业前，林川给中学老师写了一封长信，感谢老师当年鼓励他参加演讲比赛。但他一直觉得文字不够好，没有寄出。多年后，他回母校参加活动，才知道老师已经退休。校长帮他联系上老师。电话里，老师听完信的内容后说：“我不记得自己说过那些话，但很高兴它们帮助了你。”林川这才明白，表达感谢不必等到句子完美，真诚本身就有力量。后来，他养成了及时向别人表示感谢的习惯。',
     'items': [Q(63, 'B', '林川为什么没有寄信？', ['不知道地址', '觉得文字不够好', '老师拒绝收信', '信被同学拿走']), Q(64, 'A', '老师听完后有什么反应？', ['感到高兴', '要求重写', '非常生气', '没有回答']), Q(65, 'C', '林川明白了什么？', ['比赛比学习重要', '老师记得每句话', '真诚比完美表达重要', '感谢只能写信']), Q(66, 'D', '后来林川养成什么习惯？', ['参加更多比赛', '经常回母校', '保存所有旧信', '及时表达感谢'])]},
    {'scope': '67-70', 'title': '会“呼吸”的墙', 'passage': '传统土墙并不是真的会呼吸，但它能吸收和释放空气中的水分，使室内湿度保持相对稳定。建筑师赵宁在修复一座老房子时，没有用水泥完全覆盖旧墙，而是先分析当地土壤，再按传统比例加入植物纤维。施工速度因此慢了不少，却保留了墙体调节湿度的能力。雨季过后，监测数据表明，房间内部比采用普通水泥墙的房间更舒适。赵宁认为，传统经验不应该被简单复制，也不该被轻易放弃。只有经过科学检验，才能在现代生活中发挥新的价值。',
     'items': [Q(67, 'B', '土墙怎样调节室内湿度？', ['制造更多热量', '吸收和释放水分', '阻止空气进入', '依靠电力设备']), Q(68, 'C', '赵宁为什么没有用水泥覆盖旧墙？', ['水泥价格太高', '工程时间不够', '要保留调湿能力', '居民强烈反对']), Q(69, 'A', '监测数据说明什么？', ['修复后的房间更舒适', '施工速度明显加快', '植物纤维没有作用', '雨季室内更加潮湿']), Q(70, 'D', '赵宁如何看待传统经验？', ['必须完全照搬', '只适合老房子', '应当全部放弃', '应经科学检验后利用'])]},
]

writing = {
    '71': {'prompt': '请根据下面四张图，写一篇不少于100字的作文，写出发生在李明和伙伴们身上的故事。',
           'answer': '周末，李明和伙伴们到河边散步，发现岸边堆着不少塑料瓶和纸袋。大家本来只想拍照，却觉得美丽的风景不应该被垃圾破坏。于是，他们向附近商店借来手套和袋子，一起把垃圾分类收集。清理结束后，他们在空地上立了一块“请带走垃圾”的小牌子。几周后再来时，河岸干净了许多，还有游客主动加入清洁。李明明白了，保护环境不一定要做大事，从一次弯腰开始，也能影响更多人。'},
    '72': {'topic': '给自己留一点儿时间',
           'prompt': '请以“给自己留一点儿时间”为题，写一篇不少于200字的作文。',
           'answer': '给自己留一点儿时间\n现代生活的节奏越来越快，我们常常把一天安排得很满：学习、工作、回复消息、完成各种计划。忙碌似乎代表着充实，但如果长期没有停下来思考的机会，人就容易失去方向。\n给自己留一点儿时间，并不是浪费时间。每天散步十分钟、安静地读几页书，或者认真整理当天的想法，都能帮助我们发现真实的需要。去年我准备一次重要考试时，把所有空闲都用来做题，结果效率越来越低。后来我每天晚上留出半小时运动，不看手机，也不讨论成绩。休息之后，我反而能更集中地学习。\n当然，留给自己的时间也需要合理安排，不能成为逃避责任的理由。真正的休息，是为了恢复力量、认识自己，然后更清楚地回到生活中。愿我们在追赶目标的同时，也能偶尔放慢脚步，听一听内心的声音。'},
}
oral = {
    '73': {'transcript': '一位年轻人每天经过同一座桥，总觉得桥边的灯太暗。有一天，他发现一位老人正在擦灯罩。老人说，灯并没有变暗，只是灰尘挡住了光。年轻人听后主动帮忙。灯罩擦干净以后，桥面立刻明亮起来。他明白了，有些问题不一定需要更换新的东西，先认真清理和维护，也许就能找到简单的解决办法。',
           'answer': '复述时应包括桥灯变暗、老人清理、年轻人帮助以及从维护中得到启发等要点。'},
    '74': {'transcript': '学校准备举办旧书交换活动。负责的同学原来只打算按书价分类，一位老师却建议先让每位参加者写一句推荐理由。活动当天，这些短短的文字吸引了很多人。大家不但换到了想读的书，还通过推荐发现了兴趣相近的朋友。组织者因此认识到，物品交换也可以成为人与人交流的机会。',
           'answer': '复述时应包括旧书交换、写推荐理由、吸引参加者和促进交流等要点。'},
    '75': {'answer': '小雨在公交站发现一只装有证件和现金的钱包。她和同伴先查看附近是否有人寻找，又把钱包交给站务人员，并留下联系方式。当天晚上，失主来电表示感谢。第二天，小雨收到一张手写感谢卡，觉得诚实的选择让自己十分安心。'},
    '76': {'question': '你认为面对不同意见时，怎样才能进行有效沟通？',
           'answer': '我认为首先要认真听完对方的理由，不急着否定。然后把事实、感受和建议分开说明，避免用带有攻击性的语言。双方还可以先找共同目标，再讨论具体办法。如果一时无法一致，也应尊重差异并约定以后继续沟通。'},
    '77': {'question': '请谈谈一次你通过坚持完成困难任务的经历。',
           'answer': '我曾负责一次小组展示，开始时资料很多，成员时间也不一致。我把任务分成每天可以完成的小部分，并定期确认进度。中间虽然修改了几次方案，但我们没有放弃，最后按时完成展示。这次经历让我懂得，坚持不是重复同一动作，而是遇到问题后继续调整方法。'},
}


def badge(im, n):
    """Number badge in the top-right, official-sample style."""
    d = ImageDraw.Draw(im)
    w, h = im.size
    r = max(28, w // 18)
    x, y = w - r - 16, 16
    d.ellipse((x, y, x + r, y + r), fill='#1d2a36')
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', int(r * 0.7))
    except Exception:
        font = ImageFont.load_default()
    text = str(n)
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text((x + (r - tw) / 2, y + (r - th) / 2 - 2), text, fill='white', font=font)
    return im


def compose_grid(paths, cols, rows, dest, gap=18, label=True):
    imgs = [badge(Image.open(p).convert('RGB'), i + 1) if label else Image.open(p).convert('RGB')
            for i, p in enumerate(paths)]
    # uniform cell size
    cw, ch = 640, 480
    out = Image.new('RGB', (cols * cw + (cols + 1) * gap, rows * ch + (rows + 1) * gap), 'white')
    for i, im in enumerate(imgs):
        im = im.copy()
        im.thumbnail((cw, ch), Image.Resampling.LANCZOS)
        canvas = Image.new('RGB', (cw, ch), 'white')
        canvas.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
        # thin frame
        d = ImageDraw.Draw(canvas)
        d.rectangle((0, 0, cw - 1, ch - 1), outline='#526a75', width=4)
        x = gap + (i % cols) * (cw + gap)
        y = gap + (i // cols) * (ch + gap)
        out.paste(canvas, (x, y))
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest, quality=90, optimize=True)
    return dest


def artwork():
    folder, dest_dir = set_paths(SET_NO)
    paths = [folder / f'w71-{i}.jpg' for i in range(1, 5)]
    return compose_grid(paths, 2, 2, dest_dir / 'writing71.jpg')


def oral_art():
    folder, dest_dir = set_paths(SET_NO)
    paths = [folder / f'o75-{i}.jpg' for i in range(1, 4)]
    return compose_grid(paths, 3, 1, dest_dir / 'oral75.jpg')


def styles():
    base = ParagraphStyle('cn', fontName=CN, fontSize=15.6, leading=23,
                          textColor=colors.HexColor('#17212c'), spaceAfter=3, alignment=TA_LEFT)
    passage = ParagraphStyle('pass', parent=base, splitLongWords=0)
    opt = ParagraphStyle('opt', parent=base, fontSize=15.6, leading=20, spaceAfter=1, leftIndent=14)
    small = ParagraphStyle('small', parent=base, fontSize=11, leading=17, spaceAfter=4)
    return {
        'base': base, 'passage': passage,
        'h1': ParagraphStyle('h1', parent=base, fontSize=25, leading=34, alignment=TA_CENTER, spaceAfter=10),
        'h2': ParagraphStyle('h2', parent=base, fontSize=19, leading=28, alignment=TA_CENTER, spaceAfter=8),
        'opt': opt,
        'small': small,
        'kr': ParagraphStyle('kr', parent=base, fontName=KR, fontSize=11, leading=18, alignment=TA_LEFT),
        'cover': ParagraphStyle('cover', parent=base, fontName=KR, fontSize=30, leading=42,
                                alignment=TA_CENTER, textColor=colors.HexColor('#653094')),
        'cell_kr': ParagraphStyle('cell_kr', fontName=KR, fontSize=10, leading=14, alignment=TA_CENTER),
        'cell_cn': ParagraphStyle('cell_cn', fontName=CN, fontSize=10, leading=14, alignment=TA_CENTER),
    }


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor('#17212c')
    canvas.setFont(LAT, 8)
    canvas.drawString(43, PAGE_H - 29, 'HSK 3.0')
    w = canvas.stringWidth('HSK 3.0 ', LAT, 8)
    canvas.drawString(43 + w, PAGE_H - 29, '•')
    w2 = canvas.stringWidth('HSK 3.0 • ', LAT, 8)
    canvas.setFont(KR, 8)
    canvas.drawString(43 + w2, PAGE_H - 29, f'5급 제{SET_NO}회 모의고사')
    canvas.setStrokeColor('#a1abb5')
    canvas.line(43, PAGE_H - 37, PAGE_W - 43, PAGE_H - 37)
    canvas.line(43, 37, PAGE_W - 43, 37)
    canvas.setFont(LAT, 8)
    canvas.drawCentredString(PAGE_W / 2, 23, str(doc.page - 1))
    canvas.restoreState()


def answer_header(canvas, doc):
    canvas.saveState()
    canvas.setFillColor('#17212c')
    canvas.setFont(LAT, 8)
    canvas.drawString(43, PAGE_H - 29, 'HSK 3.0')
    w = canvas.stringWidth('HSK 3.0 ', LAT, 8)
    canvas.drawString(43 + w, PAGE_H - 29, '•')
    w2 = canvas.stringWidth('HSK 3.0 • ', LAT, 8)
    canvas.setFont(CN, 8)
    canvas.drawString(43 + w2, PAGE_H - 29, f'五级 {CN_ORD[SET_NO]}回模拟试卷')
    canvas.setStrokeColor('#a1abb5')
    canvas.line(43, PAGE_H - 37, PAGE_W - 43, PAGE_H - 37)
    canvas.line(43, 37, PAGE_W - 43, 37)
    canvas.setFont(LAT, 8)
    canvas.drawCentredString(PAGE_W / 2, 23, str(doc.page))
    canvas.restoreState()



def protect_blanks(text, font=CN, size=15.6, width=None):
    """Pre-wrap a passage so a token like ___40___ never splits across a line."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    width = (INNER_W - 14) if width is None else width
    atoms = re.findall(r'_{2,}\d+_{2,}|.', text)
    lines, cur, wcur = [], [], 0.0
    for a in atoms:
        wa = stringWidth(a, font, size)
        if cur and wcur + wa > width:
            lines.append(''.join(cur))
            cur, wcur = [a], wa
        else:
            cur.append(a)
            wcur += wa
    if cur:
        lines.append(''.join(cur))
    return '<br/>'.join(lines)

def mins(text):
    """Keep decimals like 3.5 / 3.0 from gaining a space after the period."""
    return (text.replace('3.5', '<font face="Arial">3.5</font>')
                .replace('2.5', '<font face="Arial">2.5</font>')
                .replace('3.0', '<font face="Arial">3.0</font>'))


def stacked_options(options, st):
    return [Paragraph(f'{chr(65 + i)}　{opt}', st['opt']) for i, opt in enumerate(options)]


def item_block(q, st):
    bits = [Paragraph(f'{q["number"]}.', st['base'])]
    bits += stacked_options(q['options'], st)
    bits.append(Spacer(1, 4))
    return bits


def two_col_items(items, st):
    """Official sample layout: first half in the left column, second half on the right."""
    if not items:
        return []
    mid = (len(items) + 1) // 2
    left, right = items[:mid], items[mid:]
    n = max(len(left), len(right))
    rows = []
    for i in range(n):
        l = item_block(left[i], st) if i < len(left) else [Spacer(1, 1)]
        r = item_block(right[i], st) if i < len(right) else [Spacer(1, 1)]
        rows.append([l, r])
    gap = 22
    col = (INNER_W - gap) / 2
    tab = Table(rows, colWidths=[col, col])
    tab.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (0, -1), gap),
        ('RIGHTPADDING', (1, 0), (1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    return [tab]


def choice_lines(number, options, st):
    """Place A-D on one line when they fit with >=20pt gaps; otherwise stack or wrap 2x2."""
    label = f'{number}.　'
    parts = [f'{chr(65 + i)}　{opt}' for i, opt in enumerate(options)]
    avail = INNER_W - pdfmetrics.stringWidth(label, CN, 15.6) - 4
    widths = [pdfmetrics.stringWidth(p, CN, 15.6) for p in parts]
    gaps = 20 * (len(parts) - 1)
    if sum(widths) + gaps <= avail:
        # fixed spacers of at least 20pt
        leftover = avail - sum(widths)
        spacer = max(20, leftover / (len(parts) - 1))
        data = [[Paragraph(label, st['base'])] + [Paragraph(p, st['base']) for p in parts]]
        colw = [pdfmetrics.stringWidth(label, CN, 15.6) + 6]
        for i, w in enumerate(widths):
            extra = spacer if i < len(widths) - 1 else 0
            colw.append(w + extra)
        tab = Table(data, colWidths=colw)
        tab.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 1),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        return [tab]
    # 2x2
    rows = [
        [Paragraph(label + parts[0], st['base']), Paragraph(parts[1], st['base'])],
        [Paragraph('　　' + parts[2], st['base']), Paragraph(parts[3], st['base'])],
    ]
    tab = Table(rows, colWidths=[INNER_W / 2, INNER_W / 2])
    tab.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (0, -1), 20),
        ('TOPPADDING', (0, 0), (-1, -1), 1),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    return [tab]


def letter_box(letter, st):
    inner = Table([[Paragraph(letter, ParagraphStyle('lb', parent=st['base'], alignment=TA_CENTER, spaceAfter=0, fontSize=12, leading=14))]],
                  colWidths=[16], rowHeights=[16])
    inner.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.8, colors.HexColor('#17212c')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    return inner


def order_block(block, st):
    """Official 段落排序: boxed A-E, then a horizontal □ → □ → □ → □ → □ row."""
    start, end = (int(x) for x in block['scope'].split('-'))
    nums = list(range(start, end + 1))
    story = [Paragraph(f'{block["scope"]}.', st['h2'])]
    for k, v in block['paras'].items():
        row = Table([[letter_box(k, st), Paragraph(v, st['base'])]],
                    colWidths=[22, INNER_W - 22])
        row.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (0, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        story.append(row)
        story.append(Spacer(1, 6))
    # answer row: empty boxes with arrows, numbers underneath
    box = Table([['']], colWidths=[28], rowHeights=[22])
    box.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.9, colors.HexColor('#17212c')),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    arrow = Paragraph('→', ParagraphStyle('arr', fontName=CN, fontSize=16, leading=20,
                                          alignment=TA_CENTER, spaceAfter=0))
    cells, labels = [], []
    for i, n in enumerate(nums):
        if i:
            cells.append(arrow)
            labels.append(Paragraph('', st['small']))
        cells.append(box)
        labels.append(Paragraph(f'{n}.', ParagraphStyle('nlab', parent=st['small'], alignment=TA_CENTER)))
    widths = []
    for i in range(len(nums)):
        if i:
            widths.append(28)
        widths.append(32)
    tab = Table([cells, labels], colWidths=widths)
    tab.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('LEFTPADDING', (0, 0), (-1, -1), 2),
        ('RIGHTPADDING', (0, 0), (-1, -1), 2),
    ]))
    story.append(Spacer(1, 16))
    story.append(tab)
    return KeepTogether(story)


def notes(st, n=4, width=None):
    width = width or INNER_W
    bits = [Paragraph('准备笔记：', st['base'])]
    for _ in range(n):
        bits.append(Spacer(1, 16))
        line = Table([['']], colWidths=[width], rowHeights=[1])
        line.setStyle(TableStyle([('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.grey)]))
        bits.append(line)
    return bits


def book():
    st = styles()
    story = []
    # cover
    story += [
        Spacer(1, 60),
        Paragraph('HSK3.0  5급', st['cover']), Spacer(1, 30),
        Paragraph('모의고사', st['cover']), Spacer(1, 38),
        Paragraph(f'제{SET_NO}회 모의고사', ParagraphStyle('c', parent=st['cover'], fontSize=18)),
        Spacer(1, 55),
        Paragraph('필기 72문항  ·  말하기 5문항', st['kr']),
    ]
    header = [Paragraph(x, st['cell_kr']) for x in ('영역', '문항', '시간')]
    rows = [header]
    for name, n, t in [
        ('听力', '35题', '约25分钟'),
        ('阅读', '35题', '35分钟'),
        ('写作', '2题', '40分钟'),
        ('口语', '5题', '约23分钟（含准备10分钟）'),
    ]:
        rows.append([Paragraph(name, st['cell_cn']), Paragraph(n, st['cell_cn']), Paragraph(t, st['cell_cn'])])
    tab = Table(rows, colWidths=[140, 110, 170], rowHeights=28)
    tab.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#eee7f5')),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    d = Drawing(75, 75)
    d.add(qr.QrCodeWidget(f'https://yanchunnu.github.io/-/hsk-listening.html?level=5&set={SET_NO}', barWidth=75, barHeight=75))
    story += [Spacer(1, 30), tab, Spacer(1, 30), d,
              Paragraph('QR을 스캔하면 듣기·말하기 음원을 재생합니다.', st['kr']), PageBreak()]

    # instructions only — no Hangul title (that was rendering as empty boxes in SimHei)
    story += [
        Paragraph('听力 35题，约25分钟；阅读 35题，35分钟；写作 2题，40分钟；口语 5题，约23分钟（含准备时间10分钟）。', st['base']),
        Paragraph('听力结束后，有5分钟填写答题卡。全部考试约110分钟（含填写个人信息时间5分钟）。本册不另附答题卡。', st['base']),
        PageBreak(),
    ]

    # listening part 1 in official two-column pages: 1-12, then 13-19
    story += [Paragraph('一、听力', st['h1']), Paragraph('第一部分', st['h2']),
              Paragraph('第1～19题：请选出正确答案。', st['base']), Spacer(1, 4)]
    story += two_col_items(listen[0:10], st)   # 1-10, five plus five
    story += [PageBreak()]
    story += two_col_items(listen[10:19], st)  # 11-19
    story += [PageBreak(), Paragraph('第二部分', st['h2']),
              Paragraph('第20～35题：请选出正确答案。', st['base']), Spacer(1, 4)]
    story += two_col_items(listen[19:29], st)  # 20-29
    story += [PageBreak()]
    story += two_col_items(listen[29:35], st)  # 30-35
    story += [PageBreak(), Paragraph('下面是阅读部分', st['h1']), Spacer(1, 40),
              Paragraph('请在阅读考试开始后作答', st['h2']), PageBreak()]

    story += [Paragraph('二、阅读', st['h1']), Paragraph('第一部分', st['h2']),
              Paragraph('第36～45题：请选出正确答案。', st['base'])]
    # 36-38 and 39-41 stay intact on the first reading page
    first = []
    for b in fill[:2]:
        chunk = [Paragraph(b['scope'] + '.', st['h2']), Paragraph(protect_blanks(b['passage']), st['base'])]
        for q in b['items']:
            chunk += choice_lines(q['number'], q['options'], st)
        first.append(KeepTogether(chunk))
    story += first
    story.append(PageBreak())
    last = [Paragraph(fill[2]['scope'] + '.', st['h2']), Paragraph(protect_blanks(fill[2]['passage']), st['base'])]
    for q in fill[2]['items']:
        last += choice_lines(q['number'], q['options'], st)
    story.append(KeepTogether(last))

    story += [PageBreak(), Paragraph('第二部分', st['h2']),
              Paragraph('第46～55题：段落排序。', st['base'])]
    story.append(order_block(orders[0], st))
    story += [PageBreak(), order_block(orders[1], st)]

    story += [PageBreak(), Paragraph('第三部分', st['h2']),
              Paragraph('第56～70题：请选出正确答案。', st['base'])]
    for idx, b in enumerate(reading):
        chunk = [Paragraph(b['scope'] + '．' + b['title'], st['h2']), Paragraph(protect_blanks(b['passage']), st['base'])]
        for q in b['items']:
            chunk.append(Paragraph(f'{q["number"]}. {q["question"]}', st['base']))
            chunk += stacked_options(q['options'], st)
            chunk.append(Spacer(1, 6))
        story.append(KeepTogether(chunk))
        if idx in (0, 1, 2):
            story.append(PageBreak())

    w71 = artwork()
    o75 = oral_art()
    story += [PageBreak(), Paragraph('下面是写作部分', st['h1']), Spacer(1, 40),
              Paragraph('请在写作考试开始后作答', st['h2']), PageBreak()]
    # 71 and 72 share one page, like the official sample
    story += [
        Paragraph('三、写作', st['h1']),
        Paragraph('第71题：看图写作。', st['base']),
        Paragraph(writing['71']['prompt'], st['base']),
        RLImage(str(w71), width=430, height=300),
        Spacer(1, 12),
        Paragraph('第72题：话题作文。', st['base']),
        Paragraph(writing['72']['prompt'], st['base']),
        PageBreak(),
        Paragraph('四、口语', st['h1']),
        Paragraph(mins('第一部分　第73～74题：听后复述（每题1.5分钟）。复述原文不印在试卷上。'), st['base']),
        Spacer(1, 50),
        Paragraph('73.　听后复述', st['base']),
        Spacer(1, 70),
        Paragraph('74.　听后复述', st['base']),
        PageBreak(),
        Paragraph('第二部分　第75题：看图说话', st['h2']),
        Paragraph('准备时间3分钟，答题时间2分钟。请根据三张图片说一段话，可以在试卷上写提纲。', st['base']),
        RLImage(str(o75), width=460, height=158),
        Spacer(1, 8),
    ]
    story += notes(st, 5)
    story += [PageBreak(), Paragraph('第三部分　第76～77题：回答问题', st['h2'])]
    for n in ('76', '77'):
        story += [
            Paragraph(f'{n}. {oral[n]["question"]}', st['base']),
            Paragraph(mins('准备时间3.5分钟，回答时间2.5分钟。'), st['small']),
        ]
        story += notes(st, 4)
        story.append(Spacer(1, 16))

    doc = SimpleDocTemplate(str(OUT / f'HSK3.0_5급_제{SET_NO:02d}회_문제지.pdf'), pagesize=A4,
                            rightMargin=55, leftMargin=55, topMargin=55, bottomMargin=55)
    doc.build(story, onFirstPage=lambda c, d: None, onLaterPages=header_footer)


def answers():
    st = styles()
    story = [Paragraph(mins(f'HSK 3.0 五级 {CN_ORD[SET_NO]}回　答案及参考内容'), st['h1']), Paragraph('答案表', st['h2'])]
    keys = {q['number']: q['answer'] for q in listen}
    for b in fill:
        for q in b['items']:
            keys[q['number']] = q['answer']
    for b in orders:
        for n, a in zip(range(int(b['scope'][:2]), int(b['scope'][-2:]) + 1), b['order'].split()):
            keys[n] = a
    for b in reading:
        for q in b['items']:
            keys[q['number']] = q['answer']
    rows = [['题号', '答案', '题号', '答案', '题号', '答案', '题号', '答案', '题号', '答案']]
    for i in range(1, 15):
        row = []
        for k in range(5):
            n = i + 14 * k
            row += [str(n), keys[n]] if n <= 70 else ['', '']
        rows.append(row)
    t = Table(rows, colWidths=[30, 30] * 5, rowHeights=22)
    t.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, -1), CN, 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8eef3')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story += [t, PageBreak(), Paragraph('写作参考', st['h1']),
              Paragraph('71.', st['h2']), Paragraph(writing['71']['answer'], st['base']),
              Spacer(1, 16), Paragraph('72. ' + writing['72']['topic'], st['h2']),
              Paragraph(writing['72']['answer'].replace('\n', '<br/>'), st['base']),
              PageBreak(), Paragraph('口语', st['h1'])]
    for n in ('73', '74'):
        story += [Paragraph(n + '. 听后复述原文', st['h2']),
                  Paragraph(oral[n]['transcript'], st['base']),
                  Paragraph('参考：' + oral[n]['answer'], st['small'])]
    story += [Paragraph('75. 看图说话参考', st['h2']), Paragraph(oral['75']['answer'], st['base'])]
    for n in ('76', '77'):
        story.append(KeepTogether([
            Paragraph(n + '. ' + oral[n]['question'], st['h2']),
            Paragraph(oral[n]['answer'], st['base']),
            Spacer(1, 8),
        ]))
    story += [PageBreak(), Paragraph('听力原文', st['h1'])]
    for q in listen:
        if q['transcript']:
            story.append(Paragraph(f'{q["number"]}. {q["transcript"]}', st['base']))
        story.append(Paragraph('问题：' + q['question'], st['small']))
    doc = SimpleDocTemplate(str(OUT / f'HSK3.0_5급_제{SET_NO:02d}회_정답및해설.pdf'), pagesize=A4,
                            rightMargin=55, leftMargin=55, topMargin=55, bottomMargin=55)
    doc.build(story, onFirstPage=answer_header, onLaterPages=answer_header)
    return keys


def save_json(keys):
    obj = {'level': 5, 'set': SET_NO, 'listening': listen, 'reading_fill': fill,
           'reading_order': orders, 'reading': reading, 'writing': writing,
           'oral': oral, 'answers': {str(k): v for k, v in keys.items()}}
    (CONTENT / f'제{SET_NO:02d}회.json').write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--set', type=int, choices=range(1, 11), required=True)
    a = ap.parse_args()
    path = CONTENT / f'제{a.set:02d}회.json'
    if not path.exists():
        raise SystemExit(f'missing {path}')
    apply_data(json.loads(path.read_text(encoding='utf-8')))
    book()
    keys = answers()
    save_json(keys)
    print('built set', SET_NO, len(listen), 'listening questions')


if __name__ == '__main__':
    main()
