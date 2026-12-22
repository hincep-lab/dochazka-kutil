package cz.kutil.dochazka.ui

import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/*
 * Tekoucí voda ve scénkách: pramen s proměnlivou šířkou, tmavšími okraji, průhledným středem
 * a odlesky, které po něm ujíždějí. Nahrazuje dřívější svítící čáry.
 */

private val Deep = Color(0xFF10406B)
private val Body = Color(0xFF3F8DC4)
private val Glint = Color(0xFFE9F7FF)

/** Pramen podél [pts]; [w0], [w1] = šířka na začátku a na konci (px), [seed] odlišuje sousední prameny. */
internal fun DrawScope.waterRibbon(pts: List<Offset>, w0: Float, w1: Float, t: Float, u: Float, alpha: Float = 1f, seed: Float = 0f) {
    val n = pts.size
    if (n < 3 || alpha <= 0.01f) return
    val nx = FloatArray(n); val ny = FloatArray(n); val half = FloatArray(n); val len = FloatArray(n)
    for (i in 0 until n) {
        val a = pts[max(0, i - 1)]; val b = pts[min(n - 1, i + 1)]
        val l = hypot(b.x - a.x, b.y - a.y).coerceAtLeast(0.001f)
        nx[i] = -(b.y - a.y) / l; ny[i] = (b.x - a.x) / l
        if (i > 0) len[i] = len[i - 1] + hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y) / u
        val q = i / (n - 1f)
        val s = len[i]
        half[i] = (w0 + (w1 - w0) * q) / 2f * (1f + (0.05f + 0.20f * q) * sin(s * 0.30f - t * 38f + seed) + (0.03f + 0.12f * q) * sin(s * 0.71f - t * 61f + seed * 2.3f))
    }
    // odlesk na levé (u vodorovného proudu horní) straně; stejná strana po celé délce, jinak by se pramen zaškrtil
    if (nx.sum() + 0.5f * ny.sum() > 0f) for (i in 0 until n) { nx[i] = -nx[i]; ny[i] = -ny[i] }
    // pás mezi příčnými polohami a..b (−1..1); [mod] ho po délce zužuje
    fun strip(a: Float, b: Float, mod: (Int) -> Float = { 1f }) = Path().apply {
        for (i in 0 until n) {
            val m = (a + b) / 2f - (b - a) / 2f * mod(i); val x = pts[i].x + nx[i] * half[i] * m; val y = pts[i].y + ny[i] * half[i] * m
            if (i == 0) moveTo(x, y) else lineTo(x, y)
        }
        for (i in n - 1 downTo 0) {
            val m = (a + b) / 2f + (b - a) / 2f * mod(i)
            lineTo(pts[i].x + nx[i] * half[i] * m, pts[i].y + ny[i] * half[i] * m)
        }
        close()
    }
    fun run(k: Float, v: Float, p: Float): (Int) -> Float = { i -> (0.55f + 0.45f * sin(len[i] * k - t * v + p + seed)).coerceIn(0.12f, 1f) }
    drawPath(strip(-1f, 1f), Deep.copy(alpha = 0.62f * alpha))
    drawPath(strip(-0.72f, 0.72f), Body.copy(alpha = 0.60f * alpha))
    drawPath(strip(0.20f, 0.78f, run(0.16f, 26f, 0f)), Glint.copy(alpha = 0.92f * alpha))
    drawPath(strip(-0.34f, 0.02f, run(0.27f, 41f, 2f)), Glint.copy(alpha = 0.34f * alpha))
    drawPath(strip(-0.86f, -0.60f, run(0.12f, 22f, 4f)), Color(0xFF9ED6F7).copy(alpha = 0.62f * alpha))
}

/** Odstřik v místě dopadu: kapky po balistické dráze a jemná vodní tříšť. */
internal fun DrawScope.waterSplash(c: Offset, k: Float, t: Float, u: Float, count: Int = 9, seed: Float = 0f) {
    if (k <= 0.02f) return
    val r = 15f * u * k
    drawCircle(Brush.radialGradient(0f to Glint.copy(alpha = 0.40f * k), 0.45f to Color(0xFF9ED6F7).copy(alpha = 0.16f * k), 1f to Color.Transparent, center = c, radius = r), r, c)
    for (i in 0 until count) {
        val q = (t * (1.9f + 0.5f * sin(i * 2.7f)) + i * 0.618f + seed) % 1f
        val a = i * 2.399f + seed
        val x = c.x + cos(a) * (6f + 20f * ((i * 0.37f) % 1f)) * u * q * (0.6f + 0.4f * k)
        val y = c.y - (30f + 16f * sin(i * 5.1f)) * u * q * (0.5f + 0.5f * k) + 48f * u * q * q
        bead(Offset(x, y), (0.7f + 1.1f * ((i * 0.71f) % 1f)) * u * (1f - 0.45f * q), k * (1f - q * q))
    }
}

/** Drobná kapka: tmavší okraj, světlo soustředěné dole, jiskra nahoře. */
internal fun DrawScope.bead(c: Offset, r: Float, a: Float) {
    if (a <= 0.02f || r <= 0.2f) return
    drawCircle(Color(0xFF1B5C92).copy(alpha = 0.85f * a), r, c)
    drawCircle(Color(0xFFA9DCF8).copy(alpha = 0.80f * a), r * 0.62f, Offset(c.x + r * 0.12f, c.y + r * 0.24f))
    drawCircle(Color.White.copy(alpha = 0.95f * a), r * 0.30f, Offset(c.x - r * 0.35f, c.y - r * 0.38f))
}
