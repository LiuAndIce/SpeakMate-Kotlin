package edu.course.speakmate.domain

import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.util.Locale

object LearningRules {
    const val FREE_DAILY_LIMIT = 20

    fun validateInput(text: String): String? = when {
        text.isBlank() -> "请先输入一句英文。"
        text.length > 500 -> "每条消息最多 500 个字符。"
        else -> null
    }

    fun isToday(time: Long, date: LocalDate = LocalDate.now()): Boolean =
        Instant.ofEpochMilli(time).atZone(ZoneId.systemDefault()).toLocalDate() == date

    fun stats(sessions: List<Session>, words: List<Word>, days: Int = 7): LearningStats {
        val today = LocalDate.now()
        val relevant = sessions.flatMap { it.messages }.filter {
            val date = Instant.ofEpochMilli(it.time).atZone(ZoneId.systemDefault()).toLocalDate()
            date in today.minusDays((days - 1).toLong())..today
        }
        val userMessages = relevant.filter { it.role == "user" }
        val minutes = sessions.sumOf { session ->
            val times = session.messages.filter { message -> relevant.contains(message) }.map { it.time }
            if (times.size > 1) ((times.max() - times.min()) / 60_000).toInt() else 0
        }
        return LearningStats(userMessages.size, relevant.count { it.correction?.corrected == true }, words.count { it.mastered }, minutes,
            (6 downTo 0).map { offset -> userMessages.count { isToday(it.time, today.minusDays(offset.toLong())) } })
    }

    fun followAlong(reference: String, actual: String): Int {
        fun tokens(text: String) = text.lowercase(Locale.ENGLISH).replace(Regex("[^a-z0-9' ]"), " ").split(Regex("\\s+")).filter { it.isNotBlank() }
        val expected = tokens(reference)
        val spoken = tokens(actual)
        if (expected.isEmpty() || spoken.isEmpty()) return 0
        var previous = IntArray(spoken.size + 1) { it }
        for (expectedIndex in expected.indices) {
            val current = IntArray(spoken.size + 1)
            current[0] = expectedIndex + 1
            for (spokenIndex in spoken.indices) {
                current[spokenIndex + 1] = minOf(current[spokenIndex] + 1, previous[spokenIndex + 1] + 1,
                    previous[spokenIndex] + if (expected[expectedIndex] == spoken[spokenIndex]) 0 else 1)
            }
            previous = current
        }
        return ((1.0 - previous.last().toDouble() / maxOf(expected.size, spoken.size)) * 100).toInt().coerceIn(0, 100)
    }
}

object LocalTutor {
    fun reply(scene: Scene, input: String, round: Int): TutorReply {
        val normalized = input.trim().lowercase(Locale.ENGLISH)
        val correction = when {
            Regex("\\bi am agree\\b").containsMatchIn(normalized) -> Correction("agree 是动词，前面不需要 am。", input.replace(Regex("i am agree", RegexOption.IGNORE_CASE), "I agree"), true)
            Regex("\\bi want coffee\\b").containsMatchIn(normalized) -> Correction("点单时加上冠词，并用 I'd like 显得更自然、礼貌。", "I'd like a coffee, please.", true)
            Regex("\\bhe go\\b").containsMatchIn(normalized) -> Correction("一般现在时中，第三人称单数主语后的动词应使用 goes。", input.replace(Regex("he go\\b", RegexOption.IGNORE_CASE), "he goes"), true)
            normalized.contains("i have a reservation") -> Correction("这句话可以直接用于入住，再补充预订姓名会更清楚。", "I have a reservation under the name Liu.", false)
            else -> Correction("本地示例未匹配到已知错误。可参考下面的情景表达；完整语义纠错需接入 AI 服务。", when (scene.id) {
                "cafe" -> "Could I have a medium latte with oat milk, please?"
                "airport" -> "Could I have a window seat, please?"
                "restaurant" -> "Could you recommend a vegetarian dish?"
                "hotel" -> "I'd like to check in, please."
                "interview" -> "I enjoy solving problems and collaborating with a team."
                else -> "Could you tell me more about the available options?"
            }, false)
        }
        val replies = when (scene.id) {
            "cafe" -> listOf("Of course! What size would you like: small, medium, or large?", "Great choice. Would you like regular milk or oat milk?", "Sure! Is that for here or to go?", "That will be five dollars. Would you like anything else?")
            "airport" -> listOf("Thank you. Are you checking in any baggage today?", "Would you prefer a window seat or an aisle seat?", "Here is your boarding pass. Your flight leaves from gate B12.")
            "restaurant" -> listOf("Right this way. Would you like to see our specials?", "Our vegetable pasta is very popular. Do you have any allergies?", "Certainly. Would you like anything to drink?")
            "hotel" -> listOf("May I have your name and passport, please?", "Your room includes breakfast. Would you like help with your luggage?", "Checkout is at eleven. Enjoy your stay!")
            "interview" -> listOf("Can you describe a project you are proud of?", "How did you solve the most challenging problem?", "What did you learn from that experience?")
            else -> listOf("That sounds interesting. Could you explain your priorities?", "What timeline would work for your team?", "How can we make this beneficial for both sides?")
        }
        val text = when {
            normalized.contains("thank") -> "You're very welcome! Is there anything else I can help you with?"
            normalized.contains("repeat") -> "Of course. Let me say that again: ${replies[(round - 1).coerceAtLeast(0) % replies.size]}"
            else -> replies[(round - 1).coerceAtLeast(0) % replies.size]
        }
        return TutorReply(text, correction, scene.vocabulary)
    }
}
