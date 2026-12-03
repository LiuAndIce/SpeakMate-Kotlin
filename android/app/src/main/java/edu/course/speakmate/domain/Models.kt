package edu.course.speakmate.domain

data class Scene(
    val id: String, val name: String, val english: String, val category: String,
    val role: String, val learnerRole: String, val level: String, val opening: String,
    val vocabulary: List<Pair<String, String>>, val premium: Boolean = false
)

object Scenes {
    val all = listOf(
        Scene("cafe", "街角咖啡馆", "A little coffee, a little conversation.", "日常生活", "咖啡师", "顾客", "A2", "Hi there! Welcome to Willow Café. What can I get for you today?", listOf("oat milk" to "燕麦奶", "to go" to "外带", "a medium latte" to "一杯中杯拿铁")),
        Scene("airport", "机场值机", "Your next adventure starts here.", "旅行出行", "值机工作人员", "旅客", "A2", "Good morning! May I see your passport and booking confirmation, please?", listOf("boarding pass" to "登机牌", "window seat" to "靠窗座位", "checked baggage" to "托运行李")),
        Scene("restaurant", "餐厅点餐", "Find your favorite words on the menu.", "日常生活", "服务员", "用餐顾客", "A2", "Welcome! Would you like a table for one or two?", listOf("reservation" to "预订", "vegetarian" to "素食的", "Could we have the bill?" to "可以帮我们结账吗？")),
        Scene("hotel", "酒店入住", "Make yourself at home, anywhere.", "旅行出行", "酒店前台", "住客", "B1", "Welcome to Harbor Hotel. Do you have a reservation with us?", listOf("check in" to "办理入住", "complimentary" to "免费的", "late checkout" to "延迟退房")),
        Scene("interview", "求职面试", "Tell your story with confidence.", "职场交流", "招聘经理", "求职者", "B1", "Thanks for coming in today. Could you tell me a little about yourself?", listOf("strengths" to "优势", "work experience" to "工作经历", "problem-solving" to "解决问题的能力")),
        Scene("business", "商务谈判", "Great ideas deserve a clear voice.", "职场交流", "商业合作方", "项目代表", "B2", "Thank you for meeting us. What would you like to propose for our partnership?", listOf("proposal" to "提案", "mutual benefit" to "互利", "negotiate" to "协商"), true)
    )
}

data class Correction(val explanation: String, val improved: String, val corrected: Boolean)
data class TutorReply(val text: String, val correction: Correction, val words: List<Pair<String, String>>)
data class Message(val role: String, val text: String, val time: Long = System.currentTimeMillis(), val correction: Correction? = null)
data class Session(val id: String, val sceneId: String, val title: String, val started: Long, val messages: List<Message>)
data class Word(val expression: String, val meaning: String, val mastered: Boolean = false)
data class User(val username: String, val nickname: String, val goal: String, val level: String, val salt: String, val passwordHash: String, val premium: Boolean = false)
data class ApiSettings(val endpoint: String = "https://speakmate.qirin.love/api/chat/completions", val key: String = "", val model: String = "deepseek-flash", val live: Boolean = false)
data class LearningStats(val rounds: Int, val corrections: Int, val mastered: Int, val minutes: Int, val dailyRounds: List<Int>)
