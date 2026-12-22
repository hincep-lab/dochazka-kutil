package cz.kutil.dochazka.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.State
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.res.imageResource
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import cz.kutil.dochazka.R
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

/*
 * Potrubní okruh kolem celého přehledu: dole hlavní přívod s ventilem, odtud voda stoupá prosklenými
 * úseky po obou stranách a nahoře vytéká sprchou do nádoby. Díly: tools/render3d/ramecek.py (8 px = 1 dp).
 * Horní trubka se sprchou patří k začátku stránky a odjíždí s ní, boky a přívod drží u okrajů obrazovky.
 */

/** Osa bočních trubek od okraje obrazovky. */
private val SideX = 9.dp
/** Osa horní trubky od začátku stránky. */
private val TopY = 13.dp
/** Osa spodní trubky od spodního okraje. */
private val BottomY = 21.dp

/** Vodorovný okraj obsahu, aby karty nelezly pod trubky. */
val LoopPadding: Dp = 19.dp
/** Kolik místa dole patří potrubí. */
val LoopBottom: Dp = 31.dp
/** Horní hrana panelu s vodou od začátku stránky (sprcha k ní přesně dosahuje). */
val LoopPanelTop: Dp = 93.dp

private const val PX = 8f // px obrázku na dp

private class LoopArt(
    val h: ImageBitmap, val v: ImageBitmap, val tl: ImageBitmap, val tr: ImageBitmap, val bl: ImageBitmap, val br: ImageBitmap,
    val jh: ImageBitmap, val jv: ImageBitmap, val inlet: ImageBitmap, val wheel: ImageBitmap, val shower: ImageBitmap,
)

/** [scroll] = posun stránky v px (čte se až při kreslení). */
@Composable
fun PipeLoop(clock: State<Float>, water: WaterState, working: Boolean, animate: Boolean, scroll: () -> Int, modifier: Modifier = Modifier) {
    val art = LoopArt(
        ImageBitmap.imageResource(R.drawable.f_rovna_h), ImageBitmap.imageResource(R.drawable.f_rovna_v),
        ImageBitmap.imageResource(R.drawable.f_roh_tl), ImageBitmap.imageResource(R.drawable.f_roh_tr),
        ImageBitmap.imageResource(R.drawable.f_roh_bl), ImageBitmap.imageResource(R.drawable.f_roh_br),
        ImageBitmap.imageResource(R.drawable.f_spojka_h), ImageBitmap.imageResource(R.drawable.f_spojka_v),
        ImageBitmap.imageResource(R.drawable.f_privod), ImageBitmap.imageResource(R.drawable.f_kolo), ImageBitmap.imageResource(R.drawable.f_sprcha),
    )
    // kolečko ventilu: doleva se otevírá, doprava zavírá
    val wheel = remember { Animatable(if (working) -270f else 0f) }
    var first by remember { mutableStateOf(true) }
    LaunchedEffect(working) {
        val to = if (working) -270f else 0f
        if (first || !animate) wheel.snapTo(to) else wheel.animateTo(to, tween(1100, easing = FastOutSlowInEasing))
        first = false
    }
    // sklo s vodou se překresluje pořád, kov jen při posunu stránky nebo otočení ventilu
    Canvas(modifier.fillMaxSize()) { loop(art, water, scroll(), if (animate) clock.value else 0f, null) }
    Canvas(modifier.fillMaxSize().graphicsLayer()) { loop(art, water, scroll(), if (water.valveSpin > 0f && animate) clock.value else 0f, wheel.value) }
}

/** [wheel] = null kreslí jen sklo s vodou, jinak jen kov s kolečkem ventilu v daném natočení. */
private fun DrawScope.loop(art: LoopArt, water: WaterState, scroll: Int, t: Float, wheel: Float?) {
        val u = density
        val lx = SideX.toPx()
        val rx = size.width - lx
        val by = size.height - BottomY.toPx()
        val ty = TopY.toPx() - scroll
        val sx = size.width - LoopPadding.toPx() - FaucetNozzleFromEnd.toPx()
        val cx = size.width / 2
        val topSeen = ty > -120 * u
        // prosklené úseky (poměr k výšce obrazovky, ať sedí na každém telefonu)
        val g0 = size.height * 0.36f
        val g1 = size.height * 0.66f
        val hb = 44 * u // odkud smí být sklo za rohem
        val bIn = cx - 46 * u
        val tl0 = lx + 38 * u
        val tl1 = sx - 40 * u

        // cesta vody od ventilu: spodek, bok, vršek
        val side = max(by - max(ty, -40 * u), 1f)
        val whole = (cx - lx) + side + (sx - lx)
        val front = water.fill * whole
        val speed = water.flow

        if (wheel == null) {
        // --- voda a sklo (pod kovem, konce schová šroubení) ---
        for (left in listOf(true, false)) {
            val x = if (left) lx else rx
            val dir = if (left) -1f else 1f
            glass(Offset(cx + dir * 46 * u, by), Offset(x - dir * hb, by), 46 * u, front, speed, t, u, 0.3f)
            glass(Offset(x, g1), Offset(x, g0), (cx - lx) + (by - g1), front, speed, t, u, if (left) 1.1f else 2.7f)
        }
        if (topSeen) glass(Offset(tl0, ty), Offset(tl1, ty), (cx - lx) + side + (tl0 - lx), front, speed, t, u, 4.2f)
            return
        }

        // --- kov ---
        fun h(x0: Float, x1: Float, y: Float) { if (x1 > x0) img(art.h, x0, y - 15 * u, x1 - x0, 30 * u) }
        fun v(x: Float, y0: Float, y1: Float) { if (y1 > y0) img(art.v, x - 15 * u, y0, 30 * u, y1 - y0) }
        fun jh(x: Float, y: Float) = img(art.jh, x - 10 * u, y - 15 * u, 20 * u, 30 * u)
        fun jv(x: Float, y: Float) = img(art.jv, x - 15 * u, y - 10 * u, 30 * u, 20 * u)
        val vTop = if (topSeen) ty + 29 * u else 0f
        for (x in listOf(lx, rx)) { v(x, vTop, g0 - 9 * u); v(x, g1 + 9 * u, by - 29 * u) }
        h(lx + 29 * u, lx + hb - 9 * u, by); h(rx - hb + 9 * u, rx - 29 * u, by)
        h(bIn + 9 * u, cx - 29 * u, by); h(cx + 29 * u, size.width - bIn - 9 * u, by)
        if (topSeen) h(tl1 + 9 * u, sx - 30 * u, ty)
        for (x in listOf(lx, rx)) { jv(x, g0); jv(x, g1) }
        jh(lx + hb, by); jh(rx - hb, by); jh(bIn, by); jh(size.width - bIn, by)
        corner(art.bl, lx, by, false, true, u); corner(art.br, rx, by, true, true, u)
        img(art.inlet, cx - 30 * u, by - 26 * u, 60 * u, 46 * u)
        val jig = if (water.valveSpin > 0f) 0.6f * u * sin(t * 60f) * (1f - water.valveSpin) else 0f
        rotate(wheel, Offset(cx, by)) { img(art.wheel, cx - 18 * u + jig, by - 18 * u, 36 * u, 36 * u) }
        if (topSeen) {
            h(sx + 30 * u, rx - 29 * u, ty)
            jh(tl0, ty); jh(tl1, ty)
            corner(art.tl, lx, ty, false, false, u); corner(art.tr, rx, ty, true, false, u)
            img(art.shower, sx - 45 * u, ty - 10 * u, 90 * u, 104 * u, crop = 14f)
        }
}

private fun DrawScope.corner(i: ImageBitmap, x: Float, y: Float, right: Boolean, bottom: Boolean, u: Float) =
    img(i, if (right) x - 30 * u else x - 10 * u, if (bottom) y - 30 * u else y - 10 * u, 40 * u, 40 * u)

/** Obrázek do obdélníku; [crop] = kolik dp ubrat z obou boků. */
private fun DrawScope.img(i: ImageBitmap, x: Float, y: Float, w: Float, h: Float, crop: Float = 0f) {
    val c = (crop * PX).roundToInt()
    val k = w / i.width
    val x0 = (x + c * k).roundToInt(); val y0 = y.roundToInt()
    drawImage(
        i, IntOffset(c, 0), IntSize(i.width - 2 * c, i.height), IntOffset(x0, y0),
        IntSize((x + w - c * k).roundToInt() - x0, (y + h).roundToInt() - y0), filterQuality = FilterQuality.Medium,
    )
}

/**
 * Prosklený úsek z [a] do [b] po směru proudění; [from] = vzdálenost začátku od ventilu, [front] = kam voda dosáhla.
 * Světlo dopadá zleva a shora stejně jako na kov.
 */
private fun DrawScope.glass(a: Offset, b: Offset, from: Float, front: Float, speed: Float, t: Float, u: Float, seed: Float) {
    val len = max(abs(b.x - a.x), abs(b.y - a.y))
    if (len < 12 * u) return
    val hor = abs(b.x - a.x) > abs(b.y - a.y)
    val d = Offset((b.x - a.x) / len, (b.y - a.y) / len)
    val r = 5.4f * u
    fun rect(s0: Float, s1: Float, v0: Float, v1: Float, brush: Brush) {
        val p = Offset(a.x + d.x * s0, a.y + d.y * s0); val q = Offset(a.x + d.x * s1, a.y + d.y * s1)
        val x0 = min(p.x, q.x) + if (hor) 0f else v0; val y0 = min(p.y, q.y) + if (hor) v0 else 0f
        drawRect(brush, Offset(x0, y0), if (hor) Size(s1 - s0, v1 - v0) else Size(v1 - v0, s1 - s0))
    }
    fun across(vararg c: Pair<Float, Color>) = if (hor) Brush.verticalGradient(*c, startY = a.y - r, endY = a.y + r) else Brush.horizontalGradient(*c, startX = a.x - r, endX = a.x + r)
    fun solid(c: Color) = androidx.compose.ui.graphics.SolidColor(c)
    fun at(s: Float, v: Float) = if (hor) Offset(a.x + d.x * s, a.y + v) else Offset(a.x + v, a.y + d.y * s)
    // prázdná trubka
    rect(0f, len, -r, r, across(0f to Color(0xE6071426), 0.5f to Color(0x99102A48), 1f to Color(0xE6050F1E)))
    val wet = (front - from).coerceIn(0f, len)
    if (wet > 0.5f) {
        val w = r * 0.90f
        rect(0f, wet, -w, w, across(0f to Color(0xFF072A4C), 0.20f to Color(0xFF2B82BE), 0.38f to Color(0xFF14507F), 0.62f to Color(0xFF0E3F69), 0.86f to Color(0xFF3B9BD8), 1f to Color(0xFF082C50)))
        // prameny a bublinky unášené proudem
        val run = t * 74 * u
        val move = max(speed, if (wet < len) 1f else 0f)
        for (i in 0 until (len / (20 * u)).toInt() + 2) {
            val l = (34f + 20f * sin(i * 2.7f + seed)) * u
            val span = len + 2 * l
            val s = (run * (1f + 0.17f * (i % 3)) * move + i * 41 * u + seed * 31 * u) % span - l
            val s0 = max(s, 0f); val s1 = min(s + l, wet)
            if (s1 > s0 + u) {
                // pramen světla, který se na obou koncích vytrácí
                val v = w * 0.72f * sin(i * 2.4f + seed); val hw = (0.45f + 0.35f * ((i * 0.37f) % 1f)) * u
                val c = Color(0xFFCDEEFF); val a1 = 0.30f + 0.25f * ((i * 0.61f) % 1f)
                val p = at(s, 0f); val q = at(s + l, 0f)
                rect(s0, s1, v - hw, v + hw, Brush.linearGradient(0f to c.copy(alpha = 0f), 0.65f to c.copy(alpha = a1), 1f to c.copy(alpha = 0f), start = p, end = q))
            }
        }
        for (i in 0 until (len / (42 * u)).toInt() + 1) {
            val s = (run * 0.82f * move + i * 45 * u + seed * 17 * u) % len
            if (s < wet - 2 * u) bead(at(s, w * 0.6f * sin(i * 2.3f + seed + t * 1.7f)), (0.9f + 0.5f * ((i * 0.37f) % 1f)) * u, 0.75f)
        }
        // čelo vody při napouštění a vypouštění
        if (wet < len) rect(max(wet - 1.6f * u, 0f), wet, -w, w, across(0f to Color(0x66FFFFFF), 0.4f to Color(0xFFE9F7FF), 1f to Color(0x66FFFFFF)))
    }
    // sklo: silný odlesk na straně okna, slabší naproti, jasné hrany
    rect(0f, len, -0.62f * r, -0.62f * r + 1.7f * u, solid(Color(0xB3F2FAFF)))
    rect(0f, len, -0.18f * r, -0.18f * r + 0.6f * u, solid(Color(0x33FFFFFF)))
    rect(0f, len, 0.58f * r, 0.58f * r + 0.9f * u, solid(Color(0x669CCFF2)))
    rect(0f, len, -r, -r + 0.7f * u, solid(Color(0x80CFE9FF)))
    rect(0f, len, r - 0.7f * u, r, solid(Color(0x66A9CFEE)))
}
