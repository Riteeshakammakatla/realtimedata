import scala.io.Source

/**
 * Lightweight, English-oriented, lexicon-based sentiment baseline (VADER-style).
 * Not a trained model. Lexicon: VADER (MIT licence, C.J. Hutto) bundled as lexicon.txt.
 *
 *  - sums word valences
 *  - negation ("not good") flips and dampens valence (x -0.74) within 3 preceding tokens
 *  - intensifiers ("very good") add +/-0.293, dampeners ("slightly") subtract
 *  - "but": words before weigh 0.5, after weigh 1.5
 *  - compound = s / sqrt(s*s + 15) in [-1, 1]
 *  - label: >= 0.05 positive, <= -0.05 negative, otherwise neutral
 */
object SentimentAnalyzer extends Serializable {

  lazy val lexicon: Map[String, Double] = {
    val in = getClass.getResourceAsStream("/lexicon.txt")
    require(in != null, "lexicon.txt not found on classpath")
    val src = Source.fromInputStream(in, "UTF-8")
    try {
      src.getLines()
        .map(_.split("\t"))
        .filter(a => a.length >= 2 && a(0).nonEmpty)
        .flatMap(a => scala.util.Try(a(0).toLowerCase -> a(1).toDouble).toOption)
        .toMap
    } finally src.close()
  }

  private val Negations = Set(
    "not", "no", "never", "none", "nobody", "nothing", "neither", "nor", "nowhere", "cannot", "without",
    "isnt", "isn't", "arent", "aren't", "wasnt", "wasn't", "werent", "weren't", "dont", "don't",
    "doesnt", "doesn't", "didnt", "didn't", "cant", "can't", "couldnt", "couldn't", "wont", "won't",
    "wouldnt", "wouldn't", "shouldnt", "shouldn't", "hasnt", "hasn't", "havent", "haven't",
    "hadnt", "hadn't", "aint", "ain't", "mustnt", "mustn't", "neednt", "needn't")

  private val Boosters = Set(
    "very", "really", "so", "extremely", "totally", "absolutely", "completely", "incredibly", "super",
    "highly", "hugely", "most", "more", "especially", "exceptionally", "fully", "utterly", "too", "sooo", "soo",
    "deeply", "truly", "particularly", "seriously", "damn", "freaking", "fucking")

  private val Dampeners = Set(
    "slightly", "somewhat", "barely", "hardly", "kinda", "kind", "sorta", "little", "bit", "partly",
    "marginally", "occasionally", "less", "scarcely")

  private val BoostIncr = 0.293
  private val NegScalar = -0.74

  private val UrlRe      = """(https?://\S+|www\.\S+)""".r
  private val MentionRe  = """@\w+""".r
  private val RepeatRe   = """(.)\1{2,}""".r
  private val SpaceRe    = """\s+""".r
  private val TokenTrim  = """^[^\p{L}\p{N}']+|[^\p{L}\p{N}']+$""".r

  /** lower-case; drop URLs, @mentions, '#'; squeeze repeated chars; decode common HTML entities; trim spaces */
  def clean(text: String): String = {
    if (text == null) return ""
    var t = text.toLowerCase
      .replace("&amp;", "&").replace("&quot;", "\"").replace("&lt;", "<").replace("&gt;", ">")
    t = UrlRe.replaceAllIn(t, " ")
    t = MentionRe.replaceAllIn(t, " ")
    t = t.replace("#", "")
    t = RepeatRe.replaceAllIn(t, m => java.util.regex.Matcher.quoteReplacement(m.group(1) * 2))
    SpaceRe.replaceAllIn(t, " ").trim
  }

  private def normToken(tok: String): String = TokenTrim.replaceAllIn(tok, "")

  def compound(cleanText: String): Double = {
    if (cleanText == null || cleanText.isEmpty) return 0.0
    val toks = cleanText.split(" ").map(normToken).filter(_.nonEmpty)
    val butIdx = toks.indexOf("but")
    var sum = 0.0
    var i = 0
    while (i < toks.length) {
      lexicon.get(toks(i)).foreach { base =>
        var v = base
        // intensifiers / dampeners right before the word
        if (i >= 1 && Boosters.contains(toks(i - 1))) v += math.signum(v) * BoostIncr
        else if (i >= 2 && Boosters.contains(toks(i - 2))) v += math.signum(v) * BoostIncr * 0.95
        if (i >= 1 && Dampeners.contains(toks(i - 1))) v -= math.signum(v) * BoostIncr
        // negation within the 3 preceding tokens (or a "...n't" token)
        val window = toks.slice(math.max(0, i - 3), i)
        if (window.exists(w => Negations.contains(w) || w.endsWith("n't"))) v *= NegScalar
        // "but" shifts emphasis to the second clause
        if (butIdx >= 0) v *= (if (i < butIdx) 0.5 else if (i > butIdx) 1.5 else 1.0)
        sum += v
      }
      i += 1
    }
    // exclamation emphasis (max 4)
    val excl = math.min(cleanText.count(_ == '!'), 4)
    if (sum != 0.0) sum += math.signum(sum) * excl * 0.292
    val c = sum / math.sqrt(sum * sum + 15.0)
    math.max(-1.0, math.min(1.0, c))
  }

  def label(score: Double): String =
    if (score >= 0.05) "positive" else if (score <= -0.05) "negative" else "neutral"
}
