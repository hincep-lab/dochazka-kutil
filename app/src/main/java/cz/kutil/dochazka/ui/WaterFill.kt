package cz.kutil.dochazka.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.res.imageResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import cz.kutil.dochazka.R
import cz.kutil.dochazka.core.DaySummary
import kotlin.math.PI
import kotlin.math.sin

/*
 * Odpracovaný čas jako voda: naplněné dny v kalendáři, skleněné trubice v grafu, časová osa dne.
 * Vše je nehybné, takže nic nestojí baterii.
 */

private val WaterTop = Color(0xFF4DB2F2)
private val WaterMid = Color(0xFF1F78BC)
private val WaterLow = Color(0xFF0D3F6E)
private val OverTop = Color(0xFFFFC46B)
private val OverLow = Color(0xFFD9821B)

/** Voda do výšky [level] (0..1) v obdélníku; hladina je mírně zvlněná, [seed] ji u každého dne posune. */
fun DrawScope.waterFill(r: Rect, level: Float, seed: Float = 0f, strong: Boolean = false) {
    if (level <= 0f) return
    val y = r.bottom - r.height * level.coerceIn(0.06f, 1f)
    val amp = if (level >= 0.98f) 0f else 1.1f * density
    fun wave(x: Float) = y + amp * sin((x - r.left) / r.width * 2f * PI.toFloat() + seed)
    val body = Path().apply {
        moveTo(r.left, r.bottom)
        for (i in 0..12) { val x = r.left + r.width * i / 12f; lineTo(x, wave(x)) }
        lineTo(r.right, r.bottom); close()
    }
    val a = if (strong) 1f else 0.82f
    drawPath(body, Brush.verticalGradient(0f to WaterMid.copy(alpha = a), 1f to WaterLow.copy(alpha = a), startY = y, endY = r.bottom))
    val crest = Path().apply { for (i in 0..12) { val x = r.left + r.width * i / 12f; if (i == 0) moveTo(x, wave(x)) else lineTo(x, wave(x)) } }
    // u krátkých dnů prochází hladina za údajem o hodinách: tam ať je jen naznačená
    val c = if (level < 0.55f) 0.30f else 1f
    if (amp > 0f) {
        drawPath(crest, WaterTop.copy(alpha = 0.35f), style = Stroke(4f * density))
        drawPath(crest, Color(0xFFD5F0FF).copy(alpha = 0.9f * c), style = Stroke(1.1f * density))
    }
}

/** Trubice grafu: sklo, voda do výšky [h] a nad ní oranžově přesčas [over] (px). */
fun DrawScope.waterTube(x: Float, w: Float, h: Float, over: Float) {
    val r = CornerRadius(w / 2.2f)
    val tube = Path().apply { addRoundRect(RoundRect(Rect(x, 0f, x + w, size.height), r)) }
    drawPath(tube, Color.White.copy(alpha = 0.055f))
    if (h <= 0f) return
    clipPath(tube) {
        val top = size.height - h
        drawRect(Brush.verticalGradient(listOf(WaterTop, WaterMid, WaterLow), startY = top + over, endY = size.height), Offset(x, top + over), Size(w, h - over))
        if (over > 0f) drawRect(Brush.verticalGradient(listOf(OverTop, OverLow), startY = top, endY = top + over), Offset(x, top), Size(w, over))
        drawRect(Color.White.copy(alpha = 0.85f), Offset(x, top), Size(w, 1.2f * density))
        drawRect(Color.White.copy(alpha = 0.22f), Offset(x + w * 0.18f, top), Size(w * 0.16f, h))
    }
}

private fun minuteOf(s: String): Int = s.split(":").let { (it[0].toIntOrNull() ?: 0) * 60 + (it.getOrNull(1)?.toIntOrNull() ?: 0) }

/**
 * Časová osa dne: kdy se pracovalo. Modře běžná doba, oranžově přesčas po 15:30.
 * [labels] přidá popisky hodin (detail dne).
 */
@Composable
fun DayTimeline(d: DaySummary, modifier: Modifier = Modifier, height: Dp = 7.dp, labels: Boolean = false) {
    val spans = d.pieces.map { minuteOf(it.startText()) to minuteOf(it.endText()) }
    val from = minOf(6 * 60, (spans.minOfOrNull { it.first } ?: 360) / 60 * 60)
    val to = maxOf(18 * 60, ((spans.maxOfOrNull { it.second } ?: 1080) + 59) / 60 * 60)
    Column(modifier, verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Canvas(Modifier.fillMaxWidth().height(height)) {
            val r = CornerRadius(size.height / 2)
            fun px(m: Int) = size.width * (m - from) / (to - from).toFloat()
            drawRoundRect(Color.White.copy(alpha = 0.09f), cornerRadius = r)
            val cut = 15 * 60 + 30
            for ((a, b) in spans) {
                if (b <= a) continue
                val seg = Path().apply { addRoundRect(RoundRect(Rect(px(a), 0f, px(b), size.height), r)) }
                clipPath(seg) {
                    drawRect(Brush.verticalGradient(listOf(WaterTop, WaterMid)), Offset(px(a), 0f), Size(px(b) - px(a), size.height))
                    if (d.overtimeMinutes > 0 && b > cut) {
                        val s = maxOf(a, cut)
                        drawRect(Brush.verticalGradient(listOf(OverTop, OverLow)), Offset(px(s), 0f), Size(px(b) - px(s), size.height))
                    }
                    drawRect(Color.White.copy(alpha = 0.35f), Offset(px(a), size.height * 0.16f), Size(px(b) - px(a), size.height * 0.14f))
                }
            }
        }
        if (labels) {
            Row(Modifier.fillMaxWidth()) {
                val step = if (to - from > 14 * 60) 6 else 3
                val hours = (from / 60..to / 60 step step).toList()
                hours.forEachIndexed { i, h ->
                    val last = i == hours.lastIndex
                    val next = if (last) to / 60 else hours[i + 1]
                    if (next > h) Text("$h:00", Modifier.weight((next - h).toFloat()), fontSize = 11.sp, lineHeight = 13.sp, color = Ind.textMuted, maxLines = 1, softWrap = false)
                    else Text("$h:00", fontSize = 11.sp, lineHeight = 13.sp, color = Ind.textMuted, textAlign = TextAlign.End, maxLines = 1, softWrap = false)
                }
            }
        }
    }
}

/** Chromová trubka přes celou šířku pod záhlavím – navazuje na okruh z Přehledu. */
@Composable
fun ChromeRule(modifier: Modifier = Modifier) {
    val pipe = ImageBitmap.imageResource(R.drawable.f_rovna_h)
    val joint = ImageBitmap.imageResource(R.drawable.f_spojka_h)
    Canvas(modifier.fillMaxWidth().height(16.dp)) {
        val d = 6.5.dp.toPx()
        val h = 2.5f * d
        val y = size.height / 2 - h / 2
        drawImage(pipe, IntOffset.Zero, IntSize(pipe.width, pipe.height), IntOffset(-2, y.toInt()), IntSize(size.width.toInt() + 4, h.toInt()))
        val jw = joint.width * d / 96f
        for (cx in listOf(26.dp.toPx(), size.width - 26.dp.toPx())) {
            drawImage(joint, IntOffset.Zero, IntSize(joint.width, joint.height), IntOffset((cx - jw / 2).toInt(), y.toInt()), IntSize(jw.toInt(), h.toInt()))
        }
    }
}

/** Kutil se zdviženým palcem (prázdné stavy a průvodce). */
@Composable
fun KutilThumb(height: Dp, modifier: Modifier = Modifier, flip: Boolean = false) {
    Box(modifier) {
        androidx.compose.foundation.Image(
            androidx.compose.ui.res.painterResource(R.drawable.kutil_palec), contentDescription = null,
            modifier = Modifier.height(height).graphicsLayer { scaleX = if (flip) -1f else 1f }, contentScale = androidx.compose.ui.layout.ContentScale.FillHeight,
        )
    }
}
