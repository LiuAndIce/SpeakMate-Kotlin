package edu.course.speakmate.domain

import org.junit.Assert.*
import org.junit.Test

class LearningRulesTest {
    @Test fun rejectsBlankAndOverlongMessages() {
        assertNotNull(LearningRules.validateInput("  "))
        assertNotNull(LearningRules.validateInput("a".repeat(501)))
        assertNull(LearningRules.validateInput("I'd like a coffee, please."))
    }
    @Test fun correctsKnownGrammarAndMaintainsSceneSequence() {
        val scene = Scenes.all.first()
        val first = LocalTutor.reply(scene, "I want coffee", 1)
        val second = LocalTutor.reply(scene, "Medium, please", 2)
        assertTrue(first.correction.corrected)
        assertEquals("I'd like a coffee, please.", first.correction.improved)
        assertTrue(first.text.contains("size"))
        assertTrue(second.text.contains("milk"))
    }
    @Test fun measuresTranscriptSimilarityWithInsertionsAndMissingWords() {
        assertEquals(100, LearningRules.followAlong("Hello, world!", "hello world"))
        assertEquals(0, LearningRules.followAlong("Hello world", ""))
        assertEquals(50, LearningRules.followAlong("hello world", "hello"))
        assertTrue(LearningRules.followAlong("a medium latte please", "a latte please") in 70..80)
    }
    @Test fun aggregatesOnlyActualPractice() {
        val session = Session("one", "cafe", "cafe", System.currentTimeMillis(), listOf(
            Message("user", "I want coffee"), Message("assistant", "Sure", correction = Correction("politeness", "I'd like a coffee", true))))
        val stats = LearningRules.stats(listOf(session), listOf(Word("latte", "拿铁", true)))
        assertEquals(1, stats.rounds)
        assertEquals(1, stats.corrections)
        assertEquals(1, stats.mastered)
        assertEquals(1, stats.dailyRounds.last())
    }
}
