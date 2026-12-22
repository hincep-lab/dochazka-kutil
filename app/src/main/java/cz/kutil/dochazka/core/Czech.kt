package cz.kutil.dochazka.core

/** Skloňování podle počtu: 1 den, 2–4 dny, 0 a 5+ dnů. */
object Czech {
    fun plural(n: Int, one: String, few: String, many: String): String = "$n " + when (n) {
        1 -> one
        in 2..4 -> few
        else -> many
    }

    fun days(n: Int): String = plural(n, "den", "dny", "dnů")
}
