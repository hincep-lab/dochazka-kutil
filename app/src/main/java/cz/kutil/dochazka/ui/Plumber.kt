package cz.kutil.dochazka.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.State
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

// =============================================================================================
// Instalatér Kutil – vlastní kreslená postavička (nešika s dobrým srdcem).
// Scénka: praskne trubka, Kutil přiběhne, dostane proud vody do obličeje, třikrát do trubky
// praští klíčem (je to horší), oblepí ji páskou, ukáže palec – a na odchodu uklouzne v louži.
// Vše se kreslí v Compose, žádné obrázky. Čistě pro radost – s docházkou nijak nesouvisí.
// =============================================================================================

internal object T {
    const val RUN_IN = 0.6f
    const val ARRIVE = 3.4f
    const val PEEK = 4.4f
    const val SPLASH = 5.0f
    const val DAZED = 5.6f
    const val CAP_BACK = 6.8f
    const val BONK = 7.0f
    val HITS = floatArrayOf(7.4f, 8.1f, 8.8f)
    const val TAPE = 9.6f
    const val FIXED = 11.4f
    const val THUMB = 11.6f
    const val WALK = 12.8f
    const val SLIP = 13.8f
    const val SIT = 14.4f
    const val UP = 14.9f
    const val END = 17.5f
}

/** Zvukové okamžiky scénky (čas od začátku → zvuk). */
enum class GagSound {
    BURST_START, BURST_STOP, SPLASH, SPLASH_BIG, CLANK, BOING, THUD, PLOP, GURGLE, POP, FLUSH, SNORE, SQUEAK, BURP, CHEER,
    TAPE, BUCKET, STIR, COFFEE_POUR, DRILL, SIGH, KEYS, CREAK, METAL_FALL, TOOL_DROP,
}

/** Scénky se střídají. */
enum class GagScene { PIPE, TOILET }

/** Ucpaný záchod. */
internal object T2 {
    const val RUN_IN = 0.6f
    const val ARRIVE = 3.2f
    const val PEEK = 4.0f
    val PLOPS = floatArrayOf(4.3f, 4.9f, 5.5f, 6.1f, 6.7f)
    const val GEYSER = 7.0f
    const val POP = 9.6f
    const val SIT = 10.4f
    const val UP = 11.0f
    const val FLUSH = 11.3f
    const val THUMB = 12.4f
    const val WALK = 13.4f
    const val SCARE = 14.2f
    const val END = 17.5f
}

internal val TOILET_EVENTS = listOf(
    0.05f to GagSound.GURGLE,
    T2.PLOPS[0] to GagSound.PLOP, T2.PLOPS[1] to GagSound.PLOP, T2.PLOPS[2] to GagSound.PLOP,
    T2.PLOPS[3] to GagSound.PLOP, T2.PLOPS[4] to GagSound.PLOP,
    T2.GEYSER to GagSound.SPLASH,
    T2.POP to GagSound.POP,
    T2.SIT - 0.1f to GagSound.THUD,
    T2.FLUSH to GagSound.FLUSH,
    T2.SCARE to GagSound.GURGLE,
    T2.SCARE + 0.1f to GagSound.BOING,
)

internal fun endOf(scene: GagScene) = if (scene == GagScene.PIPE) T.END else T2.END

internal val GAG_EVENTS = listOf(
    0.05f to GagSound.BURST_START,
    T.SPLASH to GagSound.SPLASH,
    T.HITS[0] to GagSound.CLANK, T.HITS[1] to GagSound.CLANK, T.HITS[2] to GagSound.CLANK,
    T.FIXED to GagSound.BURST_STOP,
    T.SLIP to GagSound.BOING,
    T.SIT - 0.05f to GagSound.THUD,
)

/**
 * Dílna dole na hlavní obrazovce: trubka, vpusť a Kutil. Scénka se spustí po zahájení práce,
 * pak občas sama (jednou za pár minut, jen při práci) a kdykoli po klepnutí.
 */
@Composable
fun PlumberWorkshop(
    clock: State<Float>,
    water: WaterState,
    animate: Boolean,
    working: Boolean,
    onSound: (GagSound) -> Unit,
    modifier: Modifier = Modifier,
    /** Jen pro testovací snímky: pevný okamžik scénky. */
    fixedElapsed: Float? = null,
    fixedScene: GagScene? = null,
) {
    val start = remember { mutableFloatStateOf(-100f) }
    val smoother = remember { PoseSmoother() }
    val sceneIdx = remember { androidx.compose.runtime.mutableIntStateOf((Math.random() * 2).toInt()) }
    val scene = fixedScene ?: GagScene.entries[sceneIdx.intValue % 2]
    val running = { t: Float -> t - start.floatValue in 0f..endOf(scene) }
    // každé další spuštění = jiná scénka
    val begin = { t: Float ->
        sceneIdx.intValue++
        start.floatValue = t
        WaterClockBoost.until = t + T2.END + 1f // během scénky 60 snímků/s
    }
    // automaticky: krátce po začátku práce a pak náhodně jednou za 2,5–5 minut
    LaunchedEffect(working, animate) {
        if (!animate || !working) return@LaunchedEffect
        var next = clock.value + 4f
        snapshotFlow { clock.value }.collect { t ->
            if (t >= next && !running(t)) {
                begin(t)
                next = t + 150f + (Math.random() * 150).toFloat()
            }
        }
    }
    // zvuky ve správných okamžicích
    LaunchedEffect(animate, scene) {
        if (!animate) return@LaunchedEffect
        val events = if (scene == GagScene.PIPE) GAG_EVENTS else TOILET_EVENTS
        var prev = -1f
        snapshotFlow { clock.value - start.floatValue }.collect { e ->
            if (prev >= -1f) for ((at, s) in events) if (prev < at && e >= at) onSound(s)
            prev = e
        }
    }
    Box(
        modifier
            .fillMaxWidth()
            .height(170.dp)
            .semantics { contentDescription = "Instalatér Kutil – klepnutím spustíš scénku" }
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {
                if (animate && !running(clock.value)) begin(clock.value)
            },
    ) {
        val pipes = rememberPipeImages()
        Canvas(Modifier.fillMaxSize()) {
            val t = clock.value
            val e = fixedElapsed ?: if (animate) t - start.floatValue else -1f
            drawWorkshop(e, t, water, pipes, scene, smoother)
        }
    }
}

// ---------------------------------------------------------------------------------------------

internal fun lerp(a: Float, b: Float, k: Float) = a + (b - a) * k.coerceIn(0f, 1f)
internal fun seg(e: Float, a: Float, b: Float) = ((e - a) / (b - a)).coerceIn(0f, 1f)
internal fun ease(k: Float) = k * k * (3 - 2 * k)

internal fun sprayLevel(e: Float): Float = when {
    e < 0f || e > T.END -> 0f
    e < T.HITS[0] -> min(1f, e / 0.2f) * 0.9f
    e < T.HITS[1] -> 1.2f
    e < T.HITS[2] -> 1.5f
    e < T.TAPE -> 1.8f // čím víc tluče, tím víc to stříká
    e < T.FIXED -> lerp(1.8f, 0f, seg(e, T.TAPE + 0.4f, T.FIXED))
    else -> 0f
}

internal fun DrawScope.drawWorkshop(e: Float, t: Float, water: WaterState, pipes: PipeImages, scene: GagScene, smoother: PoseSmoother) {
    val w = size.width
    val h = size.height
    val u = 1.dp.toPx()
    val floorY = h - 14 * u
    val pipeY = 26 * u
    val d = 20 * u
    val crackX = w * 0.50f
    val drainX = w * 0.80f

    // podlaha s mokrým leskem
    drawRect(Brush.verticalGradient(listOf(Color(0x00122A4A), Color(0x88102440), Color(0xCC0A1A30)), startY = floorY - 30 * u, endY = h), Offset(0f, floorY - 30 * u), Size(w, h - floorY + 30 * u))
    drawLine(Color(0x5582B8F0), Offset(0f, floorY), Offset(w, floorY), strokeWidth = 1 * u)

    // vodorovná trubka podél stěny
    val k = d / 64f
    fun img(i: androidx.compose.ui.graphics.ImageBitmap, x: Float, y: Float, ww: Float, hh: Float) = drawImage(
        i, srcOffset = androidx.compose.ui.unit.IntOffset.Zero, srcSize = androidx.compose.ui.unit.IntSize(i.width, i.height),
        dstOffset = androidx.compose.ui.unit.IntOffset(x.toInt(), y.toInt()), dstSize = androidx.compose.ui.unit.IntSize(ww.toInt(), hh.toInt()),
        filterQuality = androidx.compose.ui.graphics.FilterQuality.High,
    )
    img(pipes.h, -2f, pipeY, w + 4f, d)
    for (cx in listOf(w * 0.12f, w * 0.88f)) img(pipes.clampH, cx, pipeY + d / 2 - pipes.clampH.height * k / 2, pipes.clampH.width * k, pipes.clampH.height * k)

    if (scene == GagScene.TOILET) {
        // vpusť a záchod místo praskliny
        drawOval(Color(0xFF0A111C), Offset(drainX + 10 * u - 22 * u, floorY - 3 * u), Size(44 * u, 9 * u))
        drawOval(Color(0xFFB7C3D0), Offset(drainX + 10 * u - 24 * u, floorY - 4 * u), Size(48 * u, 11 * u), style = Stroke(2.5f * u))
        drawToiletScene(e, t, floorY, pipeY, w, u, smoother)
        return
    }
    val spray = sprayLevel(e)
    val cracked = e in 0f..T.END
    if (cracked) {
        // prasklina
        val p = Path().apply {
            moveTo(crackX - 7 * u, pipeY + d * 0.55f); lineTo(crackX - 2 * u, pipeY + d * 0.35f)
            lineTo(crackX + 1 * u, pipeY + d * 0.7f); lineTo(crackX + 6 * u, pipeY + d * 0.45f)
        }
        drawPath(p, Color(0xFF1A2230), style = Stroke(2 * u, cap = StrokeCap.Round))
    }
    // lepicí páska
    if (e >= T.TAPE && e <= T.END) {
        val k2 = ease(seg(e, T.TAPE + 0.3f, T.FIXED))
        val tw = 22 * u * k2
        if (tw > 1) {
            drawRect(Color(0xFF9AA0A8), Offset(crackX - tw / 2, pipeY - 1 * u), Size(tw, d + 2 * u))
            for (i in 0 until 4) {
                val xx = crackX - tw / 2 + tw * (i + 0.5f) / 4
                drawLine(Color(0xFF6E747C), Offset(xx, pipeY), Offset(xx - 3 * u, pipeY + d), strokeWidth = 1 * u)
            }
            drawLine(Color.White.copy(alpha = 0.5f), Offset(crackX - tw / 2, pipeY + 4 * u), Offset(crackX + tw / 2, pipeY + 4 * u), strokeWidth = 1.5f * u)
        }
    }

    // louže pod prasklinou, která stéká k vpusti
    val puddle = when {
        e < 0f || e > T.END -> 0f
        e < T.FIXED -> min(1f, e / 4f)
        else -> 1f - seg(e, T.FIXED + 2f, T.END) * 0.6f
    }
    if (puddle > 0f) {
        val pw = (40 + 70 * puddle) * u
        drawOval(Brush.radialGradient(listOf(Color(0x8854B6FF), Color(0x2240A0FF), Color.Transparent), center = Offset(crackX + 20 * u, floorY + 2 * u), radius = pw), Offset(crackX + 20 * u - pw, floorY - 3 * u), Size(pw * 2, 10 * u))
        drawLine(Color(0x9954B6FF), Offset(crackX + 20 * u, floorY + 1 * u), Offset(lerp(crackX, drainX, puddle), floorY + 1 * u), strokeWidth = 3 * u * puddle, cap = StrokeCap.Round)
    }

    // vpusť v podlaze
    drawOval(Color(0xFF0A111C), Offset(drainX - 22 * u, floorY - 3 * u), Size(44 * u, 9 * u))
    drawOval(Color(0xFFB7C3D0), Offset(drainX - 24 * u, floorY - 4 * u), Size(48 * u, 11 * u), style = Stroke(2.5f * u))
    for (i in -2..2) drawLine(Color(0xFF55606C), Offset(drainX + i * 7 * u, floorY - 2 * u), Offset(drainX + i * 7 * u, floorY + 5 * u), strokeWidth = 1.5f * u)

    // proud vody z trubky
    if (spray > 0f) drawSpray(Offset(crackX, pipeY + d * 0.6f), spray, t, floorY, u)

    // Kutil
    if (e in 0f..T.END) {
        drawPlumber(smoother.smooth(poseAt(e, t, crackX, w, u), t, e), floorY, u)
    } else {
        // mimo scénku: jen nenápadná cedulka
        drawCircle(Color(0x33FFFFFF), 2 * u, Offset(w * 0.06f, floorY - 6 * u))
    }
}

internal fun DrawScope.drawSpray(o: Offset, s: Float, t: Float, floorY: Float, u: Float) {
    // soustředěný proud šikmo doleva dolů (tam, kde stojí Kutil) + pár odletujících kapek
    val g = 900f * u
    val jets = listOf(-1f to 1f, -0.82f to 0.75f, -1.18f to 0.55f)
    for ((k, a) in jets) {
        val vx = (95f + 55f * s) * u * k
        val vy = (-15f + 10f * k) * u
        val path = Path()
        var started = false
        var tt = 0f
        var last = o
        while (tt < 0.7f) {
            val x = o.x + vx * tt
            val y = o.y + vy * tt + 0.5f * g * tt * tt
            if (y > floorY) break
            if (!started) { path.moveTo(x, y); started = true } else path.lineTo(x, y)
            last = Offset(x, y)
            tt += 0.02f
        }
        drawPath(path, Color(0x6690D4FF).copy(alpha = 0.45f * a), style = Stroke((3f + 3f * s) * u * a, cap = StrokeCap.Round))
        drawPath(path, Color.White.copy(alpha = 0.55f * a), style = Stroke(1.2f * u, cap = StrokeCap.Round))
        // kapky letící po proudu
        for (j in 0 until 5) {
            val q = ((t * 2.2f + j / 5f + k) % 1f) * 0.7f
            val x = o.x + vx * q + (j % 2 - 0.5f) * 3 * u
            val y = o.y + vy * q + 0.5f * g * q * q
            if (y < floorY) drawDrop(Offset(x, y), (1.6f + s) * u, 1f)
        }
        // cákání na podlaze
        if (last.y > floorY - 4 * u) {
            for (j in 0 until 3) {
                val q = ((t * 3f + j / 3f) % 1f)
                drawCircle(Color(0xAA9ED8FF), 1.3f * u, Offset(last.x + (j - 1) * 6 * u * q, floorY - 10 * u * q * (1 - q) * 2))
            }
        }
    }
    // pár kapek odletujících na druhou stranu
    for (j in 0 until (3 * s).toInt() + 1) {
        val q = ((t * 1.7f + j * 0.29f) % 1f) * 0.5f
        val x = o.x + 60f * u * q
        val y = o.y - 25f * u * q + 0.5f * g * q * q
        if (y < floorY) drawCircle(Color(0xCC8FD3FF), 1.5f * u, Offset(x, y))
    }
    drawCircle(Brush.radialGradient(listOf(Color(0x5596D6FF), Color.Transparent), center = o, radius = 18 * u * s), 18 * u * s, o)
}

// ---------------------------------------------------------------------------------------------
// Scénka 2: ucpaný záchod a zvon
// ---------------------------------------------------------------------------------------------

internal fun DrawScope.drawToiletScene(e: Float, t: Float, floorY: Float, pipeY: Float, w: Float, u: Float, smoother: PoseSmoother) {
    val tx = w * 0.60f
    val rimY = floorY - 40 * u
    val bowlC = Offset(tx - 10 * u, rimY)
    // hladina v míse: bublá, při pumpování se houpe, po spláchnutí se točí
    val gurgle = e in 0f..T2.GEYSER || e in T2.SCARE..(T2.SCARE + 0.8f)
    val slosh = if (e in T2.PEEK..T2.GEYSER) 4 * u * sin(e * 13f) else 0f
    drawToilet(tx, floorY, u)
    drawOval(Color(0x664FA8E8), Offset(bowlC.x - 13 * u, rimY - 3 * u + slosh * 0.3f), Size(26 * u, 6 * u))
    if (gurgle && e >= 0f) {
        for (i in 0 until 4) {
            val q = ((t * 1.8f + i * 0.27f) % 1f)
            drawCircle(Color.White.copy(alpha = 0.8f * (1 - q)), (2f + 2f * q) * u, Offset(bowlC.x - 9 * u + i * 6 * u, rimY - 2 * u - 10 * u * q), style = Stroke(1.2f * u))
        }
    }
    // spláchnutí – vír v míse
    if (e in T2.FLUSH..(T2.FLUSH + 1.8f)) {
        val k = seg(e, T2.FLUSH, T2.FLUSH + 1.8f)
        for (i in 0 until 3) rotate(t * 500f + i * 120f, bowlC) {
            drawArc(Color.White.copy(alpha = 0.7f * (1 - k)), 0f, 120f, false, Offset(bowlC.x - 12 * u, bowlC.y - 3 * u), Size(24 * u, 6 * u), style = Stroke(1.5f * u))
        }
    }
    // gejzír
    if (e in T2.GEYSER..(T2.GEYSER + 1.6f)) {
        val k = seg(e, T2.GEYSER, T2.GEYSER + 1.6f)
        val height = (rimY - pipeY - 10 * u) * sin(min(1f, k * 2.2f) * PI.toFloat() / 2) * (1 - max0(k - 0.6f) * 2.5f)
        if (height > 0) {
            val top = rimY - height
            drawRoundRect(
                Brush.verticalGradient(listOf(Color(0xEEBFE6FF), Color(0xAA4FA8E8)), startY = top, endY = rimY),
                Offset(bowlC.x - 7 * u, top), Size(14 * u, height), cornerRadius = androidx.compose.ui.geometry.CornerRadius(7 * u),
            )
            drawLine(Color.White.copy(alpha = 0.8f), Offset(bowlC.x - 3 * u, top + 4 * u), Offset(bowlC.x - 3 * u, rimY), strokeWidth = 1.5f * u)
            for (i in 0 until 10) {
                val q = ((t * 1.3f + i * 0.1f) % 1f)
                val dx = (i - 4.5f) * 5 * u * q
                drawDrop(Offset(bowlC.x + dx, top + 30 * u * q * q), 2f * u, 1f)
            }
        }
    }
    if (e in 0f..T2.END) drawPlumber(smoother.smooth(poseToilet(e, t, tx, w, u), t, e), floorY, u)
}

internal fun max0(v: Float) = if (v < 0f) 0f else v


internal fun poseToilet(e: Float, t: Float, tx: Float, w: Float, u: Float): Pose {
    val standX = tx - 58 * u
    var x = standX
    var run = 0f
    var armR = 10f
    var armL = -10f
    var lean = 0f
    var tilt = 0f
    var sit = 0f
    var capLift = 0f
    var capSpin = 0f
    var dazed = 0f
    var grin = 0f
    var wink = false
    var thumb = false
    var closed = false
    var plunger = true
    var onFace = false
    var plungeDy = 0f
    when {
        e < T2.ARRIVE -> {
            x = lerp(-50 * u, standX, seg(e, T2.RUN_IN, T2.ARRIVE))
            run = if (e < T2.RUN_IN) 0f else 1f
            armR = 35f + 25f * sin(t * 18f); armL = -30f * sin(t * 18f)
        }
        e < T2.PEEK -> { lean = ease(seg(e, T2.ARRIVE, T2.PEEK)) * 0.5f; armR = 40f; grin = -0.5f }
        e < T2.GEYSER -> { // pumpuje zvonem
            x = standX + 14 * u
            val ph = ((e - T2.PEEK) % 0.6f) / 0.6f
            armR = 38f + 14f * sin(ph * 2 * PI.toFloat())
            armL = 30f + 14f * sin(ph * 2 * PI.toFloat())
            lean = 0.45f
            plungeDy = 4 * u * sin(ph * 2 * PI.toFloat())
            grin = -0.6f
        }
        e < T2.POP -> { // gejzír ho odhodí, zvon se mu přisaje na obličej
            val k = seg(e, T2.GEYSER, T2.GEYSER + 0.5f)
            x = standX + 8 * u - 24 * u * ease(k) + 3 * u * sin(t * 9f)
            tilt = -12f * sin(k * PI.toFloat()) + 6f * sin(t * 7f)
            onFace = true
            plunger = false
            armR = 75f + 15f * sin(t * 11f); armL = 75f + 15f * sin(t * 11f + 1f)
            capLift = 50 * u * sin(seg(e, T2.GEYSER, T2.GEYSER + 1.6f) * PI.toFloat())
            capSpin = 300f * seg(e, T2.GEYSER, T2.GEYSER + 1.6f)
        }
        e < T2.SIT -> { // plop! zvon povolí a Kutil si sedne na zadek
            val k = seg(e, T2.POP, T2.SIT)
            x = standX - 16 * u - 12 * u * k
            sit = ease(k); tilt = -40f * ease(k)
            armR = 140f; armL = 60f
            closed = true
        }
        e < T2.UP -> { x = standX - 28 * u; sit = 1f; tilt = lerp(-40f, 0f, seg(e, T2.SIT, T2.UP)); dazed = 1f }
        e < T2.THUMB -> { // vstane a spláchne
            val k = seg(e, T2.UP, T2.FLUSH)
            sit = 1f - ease(k)
            x = lerp(standX - 28 * u, standX + 20 * u, ease(seg(e, T2.UP + 0.1f, T2.FLUSH)))
            run = if (e < T2.FLUSH) 0.6f else 0f
            armR = if (e >= T2.FLUSH - 0.2f) 135f - 30f * seg(e, T2.FLUSH, T2.FLUSH + 0.3f) else 20f
        }
        e < T2.WALK -> { thumb = true; grin = 1f; wink = true; armR = 150f; x = standX + 20 * u; plunger = false }
        e < T2.SCARE -> {
            x = lerp(standX + 20 * u, standX + 70 * u, seg(e, T2.WALK, T2.SCARE))
            run = 0.5f; grin = 0.6f
            armR = 25f + 15f * sin(t * 9f); armL = -20f * sin(t * 9f)
        }
        e < T2.SCARE + 0.9f -> { // blurp! leknutí – vyskočí
            val k = seg(e, T2.SCARE, T2.SCARE + 0.9f)
            x = standX + 70 * u + 10 * u * k
            tilt = 8f * sin(k * 20f)
            capLift = 22 * u * sin(k * PI.toFloat())
            armR = 160f; armL = -160f
            closed = false
            grin = -0.8f
        }
        else -> {
            x = lerp(standX + 80 * u, w + 70 * u, ease(seg(e, T2.SCARE + 0.9f, T2.END)))
            run = 1f; grin = -0.3f
            armR = 35f + 30f * sin(t * 20f); armL = -30f * sin(t * 20f)
        }
    }
    return Pose(
        x, 1f, run, t * 14f, armR, armL, lean, tilt, sit, capLift, capSpin, e >= T2.GEYSER, dazed, grin, wink, thumb, false, closed,
        plunger = plunger, plungerOnFace = onFace, plungeDy = plungeDy,
    )
}

// ---------------------------------------------------------------------------------------------
// Póza postavičky v čase scénky
// ---------------------------------------------------------------------------------------------

internal data class Pose(
    val x: Float,
    val facing: Float, // 1 = doprava, -1 = doleva
    val run: Float, // 0..1 intenzita běhu
    val stride: Float, // fáze kroku
    val armR: Float, // úhel pravé ruky (stupně, 0 = dolů, 90 = dopředu)
    val armL: Float,
    val lean: Float, // předklon 0..1
    val tilt: Float, // otočení celé postavy (pád)
    val sit: Float, // posazení na zadek 0..1
    val capLift: Float, // jak vysoko je čepice nad hlavou
    val capSpin: Float,
    val wet: Boolean,
    val dazed: Float,
    val grin: Float,
    val wink: Boolean,
    val thumb: Boolean,
    val tape: Boolean,
    val eyesClosed: Boolean,
    val plunger: Boolean = false,
    val plungerOnFace: Boolean = false,
    val plungeDy: Float = 0f,
    /** Zvednutí nad podlahu v px (štafle, ležení). */
    val lift: Float = 0f,
    /** Co drží v ruce navíc: 0 nic, 1 štafle, 2 kachnička. */
    val carry: Int = 0,
    val zzz: Boolean = false,
    val noTool: Boolean = false,
    /** Co má na hlavě: 0 čepici, 1 kbelík (přes celou hlavu). */
    val headgear: Int = 0,
    /** Kouká přímo na diváka (když na něj ťukneš). */
    val lookAtYou: Boolean = false,
)

internal fun poseAt(e: Float, t: Float, crackX: Float, w: Float, u: Float): Pose {
    val standX = crackX - 30 * u
    var x = standX
    var facing = 1f
    var run = 0f
    var armR = 10f
    var armL = -10f
    var lean = 0f
    var tilt = 0f
    var sit = 0f
    var capLift = 0f
    var capSpin = 0f
    var dazed = 0f
    var grin = 0f
    var wink = false
    var thumb = false
    var tape = false
    var closed = false
    val wet = e >= T.SPLASH
    when {
        e < T.ARRIVE -> {
            val k = seg(e, T.RUN_IN, T.ARRIVE)
            x = lerp(-50 * u, standX, k)
            run = if (e < T.RUN_IN) 0f else 1f
            armR = 30f * sin(t * 18f); armL = -30f * sin(t * 18f)
        }
        e < T.PEEK -> { // drbe se na hlavě
            armR = 160f + 12f * sin(t * 20f)
        }
        e < T.SPLASH -> { // nakloní se k prasklině
            lean = ease(seg(e, T.PEEK, T.SPLASH))
            x = standX + 10 * u * lean
        }
        e < T.DAZED -> { // proud vody do obličeje → odletí dozadu, čepice letí
            val k = seg(e, T.SPLASH, T.DAZED)
            x = standX + 10 * u - 26 * u * ease(k)
            tilt = -14f * sin(k * PI.toFloat())
            armR = 120f; armL = -120f
            closed = true
            capLift = 60 * u * sin(k * PI.toFloat() * 0.5f)
            capSpin = 360f * k
        }
        e < T.BONK -> { // omámený, čepice padá zpět
            x = standX - 16 * u
            dazed = 1f
            val k = seg(e, T.DAZED, T.CAP_BACK)
            capLift = lerp(60 * u, 0f, ease(k)) + if (k < 1f) 8 * u * sin(k * 12f) else 0f
            capSpin = 360f + 200f * k
            if (e > T.CAP_BACK) { dazed = 0.6f; armR = 20f + 10f * sin(t * 4f) }
        }
        e < T.TAPE -> { // tluče klíčem
            x = lerp(standX - 16 * u, standX, seg(e, T.BONK, T.BONK + 0.3f))
            val phase = ((e - T.BONK) % 0.7f) / 0.7f
            armR = if (phase < 0.55f) lerp(60f, 175f, phase / 0.55f) else lerp(175f, 70f, (phase - 0.55f) / 0.45f)
            grin = -0.5f
            lean = 0.2f
        }
        e < T.THUMB -> { // lepí páskou, předkloněný
            lean = 0.75f
            tape = true
            armR = 110f + 25f * sin(t * 14f)
            armL = 95f + 25f * cos(t * 14f)
        }
        e < T.WALK -> { // palec nahoru, mrknutí
            thumb = true
            grin = 1f
            wink = true
            armR = 150f
        }
        e < T.SLIP -> { // odchází spokojeně
            x = lerp(standX, standX + 70 * u, seg(e, T.WALK, T.SLIP))
            run = 0.5f
            grin = 0.6f
            armR = 20f * sin(t * 9f); armL = -20f * sin(t * 9f)
        }
        e < T.SIT -> { // uklouzne v louži – nohy nahoru
            val k = seg(e, T.SLIP, T.SIT)
            x = standX + 70 * u + 14 * u * k
            tilt = -70f * ease(k)
            sit = ease(k)
            armR = 150f; armL = -150f
            capLift = 18 * u * sin(k * PI.toFloat())
            closed = true
        }
        e < T.UP -> {
            x = standX + 84 * u
            sit = 1f
            tilt = lerp(-70f, -10f, seg(e, T.SIT, T.UP))
            dazed = 0.8f
        }
        else -> { // vstane a odejde
            val k = seg(e, T.UP, T.END)
            sit = 1f - ease(seg(e, T.UP, T.UP + 0.4f))
            x = lerp(standX + 84 * u, w + 60 * u, ease(seg(e, T.UP + 0.4f, T.END)))
            run = if (k > 0.15f) 1f else 0f
            grin = 0.3f
            armR = 30f * sin(t * 18f); armL = -30f * sin(t * 18f)
        }
    }
    return Pose(x, facing, run, t * 14f, armR, armL, lean, tilt, sit, capLift, capSpin, wet, dazed, grin, wink, thumb, tape, closed)
}

// ---------------------------------------------------------------------------------------------
// Kreslení postavičky (buclatý instalatér v lacláčích)
// ---------------------------------------------------------------------------------------------

// Paleta – jednotný kreslený styl: plné barvy, měkké stínování, tmavá obrysová linka.
internal val Outline = Color(0x8C0A1420)
internal val Skin = Color(0xFFF4C29A)
internal val SkinShade = Color(0xFFD99670)
internal val Overalls = Color(0xFF3473D1)
internal val OverallsShade = Color(0xFF1F4C93)
internal val Shirt = Color(0xFF8FAE98)
internal val ShirtShade = Color(0xFF5F7F69)
internal val Cap = Color(0xFFF2922A)
internal val CapShade = Color(0xFFBF6410)
internal val Boot = Color(0xFF6B4428)
internal val BootShade = Color(0xFF3E2716)
internal val Hair = Color(0xFF3A2418)
internal val Ink = Color(0xFF1B1410)

/** Plynulý přechod mezi pózami: každá hodnota se k cílové blíží tlumeně (žádné skoky). */
internal class PoseSmoother {
    private var cur: FloatArray? = null
    private var lastT = 0f
    private var lastE = -10f
    /** Dočasná změna pózy (reakce na ťuknutí); plynule se do ní přejde i zpět. */
    var override: ((Pose) -> Pose)? = null
    /** Poslední vykreslená póza (kde Kutil právě stojí). */
    var last: Pose? = null
        private set
    internal fun smooth(target0: Pose, t: Float, e: Float): Pose = smooth0(override?.invoke(target0) ?: target0, t, e).also { last = it }

    private fun smooth0(target: Pose, t: Float, e: Float): Pose {
        val v = floatArrayOf(target.x, target.armR, target.armL, target.lean, target.tilt, target.sit, target.capLift, target.capSpin, target.run, target.plungeDy, target.dazed, target.grin, target.lift)
        val c = cur
        if (c == null || e < lastE || e - lastE > 0.5f) {
            cur = v; lastT = t; lastE = e
            return target
        }
        val dt = (t - lastT).coerceIn(0f, 0.1f)
        lastT = t; lastE = e
        val kFast = 1f - kotlin.math.exp(-dt * 22f)
        val kSlow = 1f - kotlin.math.exp(-dt * 11f)
        for (i in v.indices) {
            val k = if (i == 0 || i == 6 || i == 7 || i == 9 || i == 12) kFast else kSlow
            c[i] += (v[i] - c[i]) * k
        }
        return Pose(
            c[0], target.facing, c[8], target.stride, c[1], c[2], c[3], c[4], c[5], c[6], c[7], target.wet, c[10], c[11],
            target.wink, target.thumb, target.tape, target.eyesClosed, target.plunger, target.plungerOnFace, c[9],
            c[12], target.carry, target.zzz, target.noTool, target.headgear, target.lookAtYou,
        )
    }
}

internal fun DrawScope.outlined(path: Path, fill: Brush, u: Float, w: Float = 1.6f) {
    drawPath(path, fill)
    drawPath(path, Outline, style = Stroke(w * u, cap = StrokeCap.Round, join = androidx.compose.ui.graphics.StrokeJoin.Round))
}


internal fun polar(o: Offset, len: Float, deg: Float): Offset {
    val r = Math.toRadians(deg.toDouble())
    // 0° = dolů, kladné = dopředu (doprava)
    return Offset(o.x + (len * sin(r)).toFloat(), o.y + (len * cos(r)).toFloat())
}





internal fun DrawScope.drawStar(c: Offset, r: Float, color: Color) {
    val path = Path()
    for (i in 0 until 10) {
        val a = -PI / 2 + i * PI / 5
        val rr = if (i % 2 == 0) r else r * 0.45f
        val x = c.x + (rr * cos(a)).toFloat()
        val y = c.y + (rr * sin(a)).toFloat()
        if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
    }
    path.close()
    drawPath(path, color)
}


