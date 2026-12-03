package edu.course.speakmate.data

import android.content.Context
import android.util.AtomicFile
import edu.course.speakmate.domain.*
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest
import java.security.SecureRandom
import java.util.UUID

class LocalRepository(context: Context) {
    private val directory = File(context.filesDir, "learning").apply { mkdirs() }
    private val preferences = context.getSharedPreferences("account", Context.MODE_PRIVATE)
    private val usersFile = AtomicFile(File(directory, "users.json"))
    var currentUser: User? = null
        private set

    init {
        currentUser = users().firstOrNull { it.username == preferences.getString("active", "") }
    }

    private fun read(file: AtomicFile): JSONObject = try {
        JSONObject(file.openRead().bufferedReader().use { it.readText() })
    } catch (missing: java.io.FileNotFoundException) { JSONObject() }

    private fun write(file: AtomicFile, json: JSONObject) {
        val output = file.startWrite()
        try { output.write(json.toString().toByteArray(Charsets.UTF_8)); file.finishWrite(output) }
        catch (failure: Exception) { file.failWrite(output); throw failure }
    }

    private fun hash(password: String, salt: String): String =
        javax.crypto.SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
            .generateSecret(javax.crypto.spec.PBEKeySpec(password.toCharArray(), android.util.Base64.decode(salt, 0), 120000, 256))
            .encoded.joinToString("") { "%02x".format(it) }

    private fun users(): List<User> {
        val rows = read(usersFile).optJSONArray("users") ?: JSONArray()
        return (0 until rows.length()).map { index -> rows.getJSONObject(index).let {
            User(it.getString("username"), it.getString("nickname"), it.getString("goal"), it.getString("level"), it.getString("salt"), it.getString("hash"), it.optBoolean("premium"))
        } }
    }

    private fun saveUsers(items: List<User>) = write(usersFile, JSONObject().put("users", JSONArray().apply {
        items.forEach { user -> put(JSONObject().put("username", user.username).put("nickname", user.nickname).put("goal", user.goal)
            .put("level", user.level).put("salt", user.salt).put("hash", user.passwordHash).put("premium", user.premium)) }
    }))

    @Synchronized fun register(username: String, password: String, nickname: String, goal: String, level: String) {
        require(username.matches(Regex("[A-Za-z0-9_]{3,24}"))) { "账号需为 3～24 位字母、数字或下划线。" }
        require(password.length in 6..64) { "密码长度需为 6～64 位。" }
        require(nickname.isNotBlank() && nickname.length <= 20 && goal.isNotBlank() && goal.length <= 60) { "昵称最多 20 字，学习目标最多 60 字，均不能为空。" }
        require(level in listOf("A1", "A2", "B1", "B2", "C1", "C2")) { "请选择有效水平。" }
        val existing = users()
        require(existing.none { it.username == username }) { "这个账号已经存在。" }
        val salt = android.util.Base64.encodeToString(ByteArray(16).also { SecureRandom().nextBytes(it) }, android.util.Base64.NO_WRAP)
        val user = User(username, nickname, goal, level, salt, hash(password, salt))
        saveUsers(existing + user)
        currentUser = user
        preferences.edit().putString("active", username).commit()
    }

    @Synchronized fun login(username: String, password: String) {
        val user = users().firstOrNull { it.username == username } ?: error("账号或密码错误。")
        require(MessageDigest.isEqual(hash(password, user.salt).toByteArray(), user.passwordHash.toByteArray())) { "账号或密码错误。" }
        currentUser = user
        preferences.edit().putString("active", username).commit()
    }

    @Synchronized fun logout() { currentUser = null; preferences.edit().remove("active").commit() }
    @Synchronized fun upgrade() {
        val user = requireNotNull(currentUser).copy(premium = true)
        saveUsers(users().map { if (it.username == user.username) user else it })
        currentUser = user
    }

    private fun stateFile() = AtomicFile(File(directory, "${requireNotNull(currentUser).username}.json"))
    private fun state() = read(stateFile())

    @Synchronized fun sessions(): List<Session> {
        val array = state().optJSONArray("sessions") ?: JSONArray()
        return (0 until array.length()).map { index -> array.getJSONObject(index).let { session ->
            val messages = session.getJSONArray("messages")
            Session(session.getString("id"), session.getString("scene"), session.getString("title"), session.getLong("started"),
                (0 until messages.length()).map { messageIndex -> messages.getJSONObject(messageIndex).let { message ->
                    val feedback = message.optJSONObject("correction")
                    Message(message.getString("role"), message.getString("text"), message.getLong("time"), feedback?.let {
                        Correction(it.getString("explanation"), it.getString("improved"), it.getBoolean("corrected"))
                    })
                } })
        } }
    }

    @Synchronized fun saveSession(session: Session) {
        val existing = sessions().filterNot { it.id == session.id } + session
        val json = state().put("sessions", JSONArray().apply { existing.forEach { item ->
            put(JSONObject().put("id", item.id).put("scene", item.sceneId).put("title", item.title).put("started", item.started)
                .put("messages", JSONArray().apply { item.messages.forEach { message ->
                    put(JSONObject().put("role", message.role).put("text", message.text).put("time", message.time).apply {
                        message.correction?.let { put("correction", JSONObject().put("explanation", it.explanation).put("improved", it.improved).put("corrected", it.corrected)) }
                    })
                } }))
        } })
        write(stateFile(), json)
    }

    @Synchronized fun words(): List<Word> {
        val array = state().optJSONArray("words") ?: JSONArray()
        return (0 until array.length()).map { index -> array.getJSONObject(index).let { Word(it.getString("expression"), it.getString("meaning"), it.optBoolean("mastered")) } }
    }

    private fun saveWords(words: List<Word>) {
        write(stateFile(), state().put("words", JSONArray().apply { words.forEach { word ->
            put(JSONObject().put("expression", word.expression).put("meaning", word.meaning).put("mastered", word.mastered))
        } }))
    }

    @Synchronized fun collect(words: List<Pair<String, String>>) {
        val existing = words()
        saveWords(existing + words.filter { pair -> existing.none { it.expression.equals(pair.first, true) } }.distinctBy { it.first.lowercase() }.map { Word(it.first, it.second) })
    }
    @Synchronized fun toggleWord(expression: String) = saveWords(words().map { if (it.expression == expression) it.copy(mastered = !it.mastered) else it })
    @Synchronized fun deleteWord(expression: String) = saveWords(words().filterNot { it.expression == expression })
    @Synchronized fun clearHistory() = write(stateFile(), state().put("sessions", JSONArray()))
    @Synchronized fun api(): ApiSettings = state().optJSONObject("api")?.let {
        ApiSettings(it.optString("endpoint"), it.optString("key"), it.optString("model"), it.optBoolean("live"))
    } ?: ApiSettings()
    @Synchronized fun saveApi(settings: ApiSettings) = write(stateFile(), state().put("api", JSONObject()
        .put("endpoint", settings.endpoint).put("key", settings.key).put("model", settings.model).put("live", settings.live)))
    fun newSession(scene: Scene) = Session(UUID.randomUUID().toString(), scene.id, scene.name, System.currentTimeMillis(), listOf(Message("assistant", scene.opening)))
}
