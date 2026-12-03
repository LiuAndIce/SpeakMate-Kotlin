package edu.course.speakmate.ui

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.speech.RecognizerIntent
import android.speech.tts.TextToSpeech
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.*
import edu.course.speakmate.data.LocalRepository
import edu.course.speakmate.domain.*
import edu.course.speakmate.service.ConfigurableTutorService
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.Executors

class MainActivity : Activity() {
    private lateinit var repository: LocalRepository
    private lateinit var root: LinearLayout
    private val executor = Executors.newSingleThreadExecutor()
    private val tutor = ConfigurableTutorService()
    private var activeSession: Session? = null
    private var selectedScene: Scene? = null
    private var page = "home"
    private var busy = false
    private var speech: TextToSpeech? = null
    private var speechReady = false
    private var messageInput: EditText? = null
    private var followReference: String? = null
    private var restoredSessionId: String? = null
    private val green = Color.rgb(24, 99, 78)
    private val ink = Color.rgb(29, 48, 41)
    private val muted = Color.rgb(110, 125, 116)
    private val cream = Color.rgb(245, 246, 240)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        repository = LocalRepository(this)
        restoredSessionId = savedInstanceState?.getString("session")
        speech = TextToSpeech(this) { status ->
            if (status == TextToSpeech.SUCCESS) {
                val result = speech?.setLanguage(Locale.US)
                speechReady = result != null && result >= 0
            }
        }
        if (repository.currentUser == null) auth() else {
            val previous = repository.sessions().firstOrNull { it.id == restoredSessionId }
            if (previous != null) { activeSession = previous; selectedScene = Scenes.all.firstOrNull { it.id == previous.sceneId }; page = "chat" }
            render()
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        outState.putString("session", activeSession?.id)
        super.onSaveInstanceState(outState)
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()
    private fun shape(color: Int, radius: Int = 18) = GradientDrawable().apply { setColor(color); cornerRadius = dp(radius).toFloat() }
    private fun vertical() = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
    private fun text(value: String, size: Float = 15f, color: Int = ink, bold: Boolean = false) = TextView(this).apply {
        text = value; textSize = size; setTextColor(color); setLineSpacing(dp(3).toFloat(), 1f)
        if (bold) setTypeface(typeface, Typeface.BOLD)
    }
    private fun LinearLayout.label(value: String, size: Float = 15f, color: Int = ink, bold: Boolean = false): TextView {
        return text(value, size, color, bold).also { addView(it, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(10) }) }
    }
    private fun LinearLayout.card(color: Int = Color.WHITE, content: LinearLayout.() -> Unit) {
        addView(vertical().apply { background = shape(color); setPadding(dp(20), dp(20), dp(20), dp(20)); content() }, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(14) })
    }
    private fun LinearLayout.button(title: String, primary: Boolean = false, action: () -> Unit): Button {
        val result = Button(this@MainActivity).apply {
            text = title; isAllCaps = false; textSize = 14f; minHeight = dp(48)
            background = shape(if (primary) green else Color.rgb(232, 239, 230), 12)
            setTextColor(if (primary) Color.WHITE else green)
            setOnClickListener { if (!busy) action() else toast("正在处理，请稍候。") }
        }
        addView(result, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(5); bottomMargin = dp(5) })
        return result
    }
    private fun LinearLayout.input(hint: String, password: Boolean = false): EditText {
        return EditText(this@MainActivity).apply {
            this.hint = hint; textSize = 15f; setSingleLine(true)
            inputType = if (password) InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD else InputType.TYPE_CLASS_TEXT
            setPadding(dp(12), dp(10), dp(12), dp(10))
            background = shape(Color.rgb(240, 243, 236), 12)
        }.also { addView(it, LinearLayout.LayoutParams(-1, dp(54)).apply { bottomMargin = dp(12) }) }
    }
    private fun toast(message: String) = Toast.makeText(this, message, Toast.LENGTH_LONG).show()
    private fun confirm(title: String, body: String, action: () -> Unit) = AlertDialog.Builder(this)
        .setTitle(title).setMessage(body).setNegativeButton("取消", null).setPositiveButton("确认") { _, _ -> action() }.show()

    private fun shell(title: String, subtitle: String, navigation: Boolean = true, content: LinearLayout.() -> Unit) {
        root = vertical().apply { setBackgroundColor(cream); setPadding(dp(20), dp(12), dp(20), dp(8)) }
        root.label("◒  语伴  SpeakMate", 15f, green, true)
        root.label(title, 28f, ink, true)
        root.label(subtitle, 12f, muted)
        val scroll = ScrollView(this).apply { isFillViewport = true }
        val body = vertical().apply { setPadding(0, dp(10), 0, dp(20)); content() }
        scroll.addView(body)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        if (navigation) {
            val bar = LinearLayout(this).apply { gravity = Gravity.CENTER; background = shape(Color.WHITE) }
            listOf("home" to "练习", "words" to "表达本", "report" to "报告", "profile" to "我的").forEach { (target, label) ->
                bar.addView(TextView(this).apply {
                    text = label; gravity = Gravity.CENTER; textSize = 13f; setPadding(0, dp(16), 0, dp(16))
                    setTextColor(if (page == target) green else muted)
                    setOnClickListener { if (!busy) { page = target; render() } else toast("请等待本轮完成。") }
                }, LinearLayout.LayoutParams(0, -2, 1f))
            }
            root.addView(bar)
        }
        setContentView(root)
    }

    private fun auth(registering: Boolean = false) {
        shell(if (registering) "认识一下，新朋友。" else "让开口，成为日常。", "每天一点真实对话，离自信更近一点。", false) {
            card {
                label(if (registering) "创建本地学习账户" else "欢迎回到语伴", 21f, ink, true)
                val account = input("账号：3～24 位字母、数字或下划线")
                val password = input("密码：6～64 位", true)
                val nickname = if (registering) input("你的昵称") else null
                val goal = if (registering) input("学习目标，例如旅行英语") else null
                val level = if (registering) Spinner(this@MainActivity).apply {
                    adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item, listOf("A1", "A2", "B1", "B2", "C1", "C2"))
                } else null
                if (level != null) addView(level)
                button(if (registering) "注册并开始练习" else "登录", true) {
                    val username = account.text.toString().trim()
                    val secret = password.text.toString()
                    val displayName = nickname?.text?.toString()?.trim().orEmpty()
                    val target = goal?.text?.toString()?.trim().orEmpty()
                    val proficiency = level?.selectedItem?.toString().orEmpty()
                    busy = true
                    executor.execute {
                        val result = runCatching {
                            if (registering) repository.register(username, secret, displayName, target, proficiency) else repository.login(username, secret)
                        }
                        runOnUiThread { busy = false; result.onSuccess { page = "home"; render() }.onFailure { toast(it.message ?: "操作失败。") } }
                    }
                }
                button(if (registering) "已有账号，去登录" else "第一次来？创建账号") { auth(!registering) }
            }
            label("账户与学习记录保存在本机。默认使用本地示例陪练，可在设置中接入 AI 服务。", 12f, muted)
        }
    }

    private fun render() {
        when (page) { "home" -> home(); "words" -> wordbook(); "report" -> report(); "profile" -> profile(); "chat" -> chat(); "history" -> history() }
    }

    private fun home(filter: String = "全部") {
        val user = requireNotNull(repository.currentUser)
        val stats = LearningRules.stats(repository.sessions(), repository.words())
        shell("${user.nickname}，今天想聊什么？", "YOUR SMALL TALK. YOUR BIG WORLD.") {
            card(green) {
                label("TODAY'S LITTLE ADVENTURE", 11f, Color.rgb(207, 229, 178), true)
                label("从一杯咖啡，\n开始你的英语世界。", 25f, Color.WHITE, true)
                label("5 分钟练习  ·  A2 入门  ·  生活口语", 12f, Color.rgb(222, 237, 219))
                button("开始咖啡馆对话  →") { startScene(Scenes.all.first()) }
            }
            label("本周已练 ${stats.rounds} 轮     掌握 ${stats.mastered} 个表达     ${stats.minutes} 分钟", 13f, green, true)
            label("选择一个情景", 20f, ink, true)
            val filters = Spinner(this@MainActivity).apply {
                adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item, listOf("全部", "日常生活", "旅行出行", "职场交流"))
                setSelection(listOf("全部", "日常生活", "旅行出行", "职场交流").indexOf(filter))
            }
            addView(filters)
            filters.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
                override fun onNothingSelected(parent: AdapterView<*>?) = Unit
                override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) { val selected = filters.selectedItem.toString(); if (selected != filter) home(selected) }
            }
            Scenes.all.filter { filter == "全部" || it.category == filter }.forEach { scene ->
                card {
                    label("${scene.category}  /  ${scene.level}${if (scene.premium) "  /  PLUS" else ""}", 11f, green, true)
                    label(scene.name, 21f, ink, true)
                    label(scene.english, 13f, muted)
                    button("进入情景  →") { startScene(scene) }
                }
            }
        }
    }

    private fun startScene(scene: Scene) {
        if (scene.premium && repository.currentUser?.premium != true) { toast("这是会员专属情景，请到“我的”进行本地模拟开通。"); return }
        selectedScene = scene
        activeSession = repository.newSession(scene)
        repository.saveSession(requireNotNull(activeSession))
        page = "chat"
        chat()
    }

    private fun chat(draft: String = "", failure: String? = null) {
        val scene = selectedScene ?: return
        val session = activeSession ?: return
        shell(scene.name, "你：${scene.learnerRole}   /   语伴：${scene.role}   /   ${scene.level}") {
            label(if (repository.api().live) "● 在线 AI 服务" else "● 本地示例陪练 · 规则反馈", 12f, green)
            session.messages.forEach { message ->
                card(if (message.role == "user") Color.rgb(226, 236, 213) else Color.WHITE) {
                    label(if (message.role == "user") "YOU" else "WILLOW · 你的英语语伴", 10f, green, true)
                    label(message.text, 17f)
                    if (message.role == "assistant") button("朗读这句话") { speak(message.text) }
                    message.correction?.let { feedback ->
                        label("表达小贴士", 13f, green, true)
                        label(feedback.explanation, 13f, muted)
                        label(feedback.improved, 15f, green, true)
                        button("跟读更优表达") { followReference = feedback.improved; recognize() }
                    }
                }
            }
            if (busy) label("语伴正在组织回答…", 14f, green)
            if (failure != null) label(failure, 13f, Color.rgb(169, 72, 45))
            val editor = input("试着用英文说一句…").apply { setSingleLine(false); maxLines = 4; setText(draft); isEnabled = !busy }
            messageInput = editor
            button(if (failure != null) "重试发送" else "发送  ↑", true) { send(editor.text.toString()) }
            button("语音输入") { followReference = null; recognize() }
            button("返回情景列表") { page = "home"; home() }
        }
        root.post { (root.getChildAt(3) as? ScrollView)?.fullScroll(View.FOCUS_DOWN) }
    }

    private fun send(raw: String) {
        val input = raw.trim()
        LearningRules.validateInput(input)?.let { toast(it); return }
        val sessions = repository.sessions()
        val roundsToday = sessions.flatMap { it.messages }.count { it.role == "user" && LearningRules.isToday(it.time) }
        if (repository.currentUser?.premium != true && roundsToday >= LearningRules.FREE_DAILY_LIMIT) { toast("今日免费 20 轮已用完，可明天继续或模拟开通会员。"); return }
        val previous = activeSession ?: return
        val scene = selectedScene ?: return
        val pending = previous.messages + Message("user", input)
        val settings = repository.api()
        busy = true
        chat(input)
        executor.execute {
            val result = runCatching {
                val answer = tutor.respond(scene, pending, settings)
                val updated = previous.copy(messages = pending + Message("assistant", answer.text, correction = answer.correction))
                repository.saveSession(updated)
                repository.collect(answer.words)
                updated
            }
            runOnUiThread {
                busy = false
                if (!isDestroyed) result.onSuccess { activeSession = it; chat() }.onFailure { chat(input, it.message ?: "连接失败，请重试。") }
            }
        }
    }

    private fun wordbook(query: String = "") {
        val words = repository.words().filter { it.expression.contains(query, true) || it.meaning.contains(query) }
        shell("把好表达，留在身边。", "WORDS TODAY. CONFIDENCE TOMORROW.") {
            val search = input("搜索英文表达或中文释义").apply { setText(query) }
            button("搜索") { wordbook(search.text.toString().trim()) }
            if (words.isEmpty()) card { label("这里还很安静。", 20f, ink, true); label("完成一轮对话后，情景表达会自动加入。", 13f, muted) }
            words.forEach { word -> card {
                label(word.expression, 21f, ink, true); label(word.meaning, 14f, muted)
                button(if (word.mastered) "✓ 已掌握 · 点击继续复习" else "标记为已掌握") { repository.toggleWord(word.expression); wordbook(query) }
                button("听发音") { speak(word.expression) }
                button("删除表达") { confirm("删除这个表达？", word.expression) { repository.deleteWord(word.expression); wordbook(query) } }
            } }
        }
    }

    private fun report(days: Int = 7) {
        val stats = LearningRules.stats(repository.sessions(), repository.words(), days)
        shell("每一次开口，都算数。", if (days == 7) "你的近 7 天学习报告" else "你的今日学习报告") {
            button(if (days == 7) "切换到今日报告" else "切换到周报告") { report(if (days == 7) 1 else 7) }
            card(green) {
                label("${stats.rounds} 轮对话", 30f, Color.WHITE, true)
                label("${stats.corrections} 次规则/AI纠错    ${stats.minutes} 分钟练习", 14f, Color.WHITE)
                label("累计掌握 ${stats.mastered} 个表达", 14f, Color.WHITE)
            }
            card {
                label("近 7 天对话轮次", 20f, ink, true)
                stats.dailyRounds.forEachIndexed { index, count ->
                    label("${java.time.LocalDate.now().minusDays((6 - index).toLong())}    $count 轮", 12f, muted)
                    addView(ProgressBar(this@MainActivity, null, android.R.attr.progressBarStyleHorizontal).apply {
                        max = maxOf(stats.dailyRounds.maxOrNull() ?: 1, 1); progress = count; progressTintList = android.content.res.ColorStateList.valueOf(green)
                    }, LinearLayout.LayoutParams(-1, dp(10)).apply { bottomMargin = dp(12) })
                }
            }
            label(if (stats.rounds == 0) "今天，给自己一个开口的机会。" else "试着把收藏的表达带入下一轮对话。", 15f, green, true)
            button("查看完整对话历史") { page = "history"; history() }
        }
    }

    private fun history() {
        shell("那些聊过的片刻。", "对话记录保存在本机，随时回来复习。") {
            val sessions = repository.sessions().sortedByDescending { it.started }
            if (sessions.isEmpty()) card { label("还没有对话，先去选择一个情景吧。") }
            sessions.forEach { session -> card {
                label(session.title, 20f, ink, true)
                label("${SimpleDateFormat("MM-dd HH:mm", Locale.CHINA).format(Date(session.started))}  ·  ${session.messages.count { it.role == "user" }} 轮", 12f, muted)
                button("回顾 / 继续练习") {
                    activeSession = session; selectedScene = Scenes.all.first { it.id == session.sceneId }; page = "chat"; chat()
                }
            } }
        }
    }

    private fun profile() {
        val user = requireNotNull(repository.currentUser)
        shell("为下一次开口，做准备。", "学习档案与服务设置") {
            card { label(user.nickname, 24f, ink, true); label("${user.goal}  /  ${user.level}", 15f, muted); label(if (user.premium) "SpeakMate Plus · 本地模拟会员" else "免费计划 · 每日 20 轮", 13f, green) }
            if (!user.premium) card(green) {
                label("多一点可能。", 24f, Color.WHITE, true)
                label("解锁商务情景与不限轮次练习。\n课程演示：模拟开通 ¥19.90，无真实扣款。", 14f, Color.WHITE)
                button("本地模拟开通 Plus") { confirm("模拟支付 ¥19.90？", "此操作仅修改本地会员状态，不产生真实扣款。") { repository.upgrade(); profile() } }
            }
            card {
                label("API 服务尚待你填写", 18f, green, true)
                label("请在后续填写服务地址、API Key、模型名称，并完成在线联调。默认均为空。", 13f, muted)
                button("配置 AI 服务") { apiDialog() }
                button("查看对话历史") { page = "history"; history() }
                button("清空对话历史") { confirm("清空全部对话？", "当前账户的对话记录及对话统计会被删除，表达本保留。") { repository.clearHistory(); activeSession = null; profile() } }
                button("退出登录") { repository.logout(); activeSession = null; auth() }
            }
        }
    }

    private fun apiDialog() {
        val settings = repository.api()
        val form = vertical().apply { setPadding(dp(20), dp(12), dp(20), 0) }
        form.label("填写完整的 HTTPS chat/completions 地址。只支持兼容该协议的服务，其他服务需调整适配器。", 13f, muted)
        val endpoint = with(form) { input("API 地址（默认空）").apply { setText(settings.endpoint) } }
        val key = with(form) { input("API Key（默认空）", true).apply { setText(settings.key) } }
        val model = with(form) { input("模型名称（默认空）").apply { setText(settings.model) } }
        val live = CheckBox(this).apply { text = "启用真实 API"; isChecked = settings.live }
        form.addView(live)
        val dialog = AlertDialog.Builder(this).setTitle("AI 服务配置").setView(form).setNegativeButton("取消", null).setPositiveButton("保存", null).create()
        dialog.setOnShowListener { dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
            val config = ApiSettings(endpoint.text.toString().trim(), key.text.toString().trim(), model.text.toString().trim(), live.isChecked)
            if (config.live && (config.endpoint.isBlank() || config.key.isBlank() || config.model.isBlank())) toast("启用前请填齐三个配置项。")
            else if (config.live && runCatching { java.net.URL(config.endpoint).protocol == "https" }.getOrDefault(false).not()) toast("请输入 HTTPS 服务地址。")
            else { repository.saveApi(config); dialog.dismiss(); profile() }
        } }
        dialog.show()
    }

    private fun speak(value: String) {
        if (!speechReady) { toast("当前设备未提供可用的英语朗读引擎，请在系统设置中安装。"); return }
        speech?.speak(value, TextToSpeech.QUEUE_FLUSH, null, "speakmate")
    }

    private fun recognize() {
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            .putExtra(RecognizerIntent.EXTRA_LANGUAGE, "en-US").putExtra(RecognizerIntent.EXTRA_PROMPT, if (followReference == null) "说一句英文" else "请跟读：$followReference")
        try { startActivityForResult(intent, 40) } catch (missing: android.content.ActivityNotFoundException) { toast("当前设备没有语音识别服务，请使用文字输入。"); followReference = null }
    }

    @Deprecated("Android Activity result bridge")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != 40) return
        val result = if (resultCode == RESULT_OK) data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull() else null
        val reference = followReference
        followReference = null
        if (result.isNullOrBlank()) { toast("未识别到语音，可重试或输入文字。"); return }
        if (reference == null) messageInput?.setText(result)
        else AlertDialog.Builder(this).setTitle("跟读文字匹配 ${LearningRules.followAlong(reference, result)}%").setMessage("参考：$reference\n识别：$result\n\n这是识别文本相似度，不代表专业发音、音素或流利度评测。").setPositiveButton("继续练习", null).show()
    }

    @Deprecated("Android Activity back bridge")
    override fun onBackPressed() {
        if (busy) { toast("请等待本轮完成。"); return }
        if (repository.currentUser != null && page != "home") { page = "home"; render() } else super.onBackPressed()
    }
    override fun onDestroy() { speech?.stop(); speech?.shutdown(); executor.shutdown(); super.onDestroy() }
}
