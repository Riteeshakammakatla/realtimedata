import org.scalatest.funsuite.AnyFunSuite

class SentimentAnalyzerSpec extends AnyFunSuite {
  import SentimentAnalyzer._

  test("lexicon loads") { assert(lexicon.size > 7000) }

  test("clean removes urls, mentions, hash and squeezes repeats") {
    assert(clean("I LOVE this phone!! http://t.co/xyz @bob #awesome sooooo") == "i love this phone!! awesome soo")
  }

  test("positive / negative / neutral") {
    assert(label(compound(clean("I love this, it is great"))) == "positive")
    assert(label(compound(clean("I hate this, it is terrible"))) == "negative")
    assert(label(compound(clean("the bus leaves at 5"))) == "neutral")
  }

  test("negation flips") {
    assert(compound("not good") < 0)
    assert(compound("i don't like it") < 0)
  }

  test("intensifier increases magnitude") {
    assert(compound("very good") > compound("good"))
  }

  test("score in range") {
    val s = compound("love love love love love love amazing awesome great best")
    assert(s <= 1.0 && s > 0.9)
  }
}
