package cz.kutil.dochazka.ui

import android.content.res.Resources
import android.graphics.BitmapFactory
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.ColorMatrix
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

/**
 * Kutil a rekvizity jako 3D vykreslené díly (tools/render3d/kutil2.py, rekvizity.py).
 * Postava je loutka: díly se skládají na klouby podle [Pose], takže scénky zůstaly beze změny.
 */
internal object KutilArt {
    private var sprites by mutableStateOf<Map<String, ImageBitmap>>(emptyMap())
    val ready get() = sprites.isNotEmpty()
    operator fun get(name: String): ImageBitmap? = sprites[name]

    fun loadNow(res: Resources) {
        if (ready) return
        val o = BitmapFactory.Options().apply { inScaled = false }
        val m = HashMap<String, ImageBitmap>()
        for ((n, b) in KUTIL_BOXES) BitmapFactory.decodeResource(res, b.res, o)?.let { m[n] = it.asImageBitmap() }
        sprites = m
    }
}

/** Načte díly na pozadí; do té doby se Kutil prostě nekreslí. */
@Composable
internal fun LoadKutilArt() {
    val res = LocalContext.current.resources
    LaunchedEffect(Unit) { if (!KutilArt.ready) withContext(Dispatchers.IO) { KutilArt.loadNow(res) } }
}

/** Zadní ruka a noha jsou ve stínu těla. */
private val BackShade = ColorFilter.colorMatrix(ColorMatrix().apply { setToScale(0.56f, 0.57f, 0.62f, 1f) })

/** Díl [name] s kloubem v [at]; [s] = px na jednotku postavy. */
internal fun DrawScope.sprite(name: String, at: Offset, s: Float, rot: Float = 0f, flip: Boolean = false, back: Boolean = false, alpha: Float = 1f) {
    val img = KutilArt[name] ?: return
    val b = KUTIL_BOXES[name] ?: return
    val k = s * (b.x1 - b.x0) / img.width
    withTransform({
        translate(at.x, at.y)
        if (rot != 0f) rotate(rot, Offset.Zero)
        scale(if (flip) -k else k, k, Offset.Zero)
    }) {
        drawImage(img, Offset(b.x0 * s / k, b.y0 * s / k), alpha = alpha, colorFilter = if (back) BackShade else null)
    }
}

/** Měkký stín na podlaze pod věcí. */
internal fun DrawScope.floorShadow(cx: Float, floorY: Float, half: Float, u: Float, a: Float = 0.45f) {
    if (half <= 1f) return
    translate(cx, floorY) {
        scale(1f, 4.5f * u / half, Offset.Zero) {
            drawCircle(Brush.radialGradient(0f to Color.Black.copy(alpha = a), 0.55f to Color.Black.copy(alpha = a * 0.6f), 1f to Color.Transparent, center = Offset.Zero, radius = half), half, Offset.Zero)
        }
    }
}

// Klouby (dp postavy, 0 = podlaha)
private const val HIP = -31f
internal const val HEAD_X = 1.6f
internal const val HEAD_Y = -72.5f
/** O kolik klesne tělo, když si sedne. */
internal const val SIT_DROP = 20f
private const val HEAD_K = 0.86f

internal fun DrawScope.drawPlumber(p: Pose, floorY: Float, u: Float) {
    if (!KutilArt.ready) return
    val t = p.stride / 14f
    val runCycle = p.stride * 0.95f
    val bob = abs(sin(runCycle)) * 3f * u * p.run
    val breathe = 0.35f * u * sin(t * 2.2f)
    val shK = 1f - (p.lift / (90 * u)).coerceIn(0f, 0.7f)
    floorShadow(p.x, floorY, (if (abs(p.tilt) > 45f) 46f else 25f) * u * shK, u, 0.5f * shK)
    // vleže je tělo štíhlejší než dřív, tak ho dosedneme na zem
    val lying = if (p.lift < 30 * u) abs(sin(p.tilt / 180f * PI.toFloat())) * min(p.lift, 9 * u) else 0f
    translate(p.x, floorY - bob + p.sit * SIT_DROP * u - p.lift + lying) {
        if (p.carry == 1) drawCarriedLadder(p.facing, u)
        scale(p.facing, 1f, pivot = Offset.Zero) {
            rotate(p.tilt + 5f * p.run, pivot = Offset(0f, -12 * u)) {
                // nohy: nejdřív zadní; nohavice jdou přes botu
                for (side in listOf(-1, 1)) {
                    val ph = runCycle + if (side > 0) 0f else PI.toFloat()
                    val stand = 1f - p.sit
                    val thigh = sin(ph) * 34f * p.run * stand + 80f * p.sit
                    val knee = (max0(-sin(ph + 0.9f)) * 62f * p.run + 3f) * stand - 8f * p.sit
                    val hip = Offset((side * 4.2f + 0.5f) * u, (HIP + 1f) * u)
                    val k = polar(hip, 13.5f * u, thigh)
                    val ankle = polar(k, 12.5f * u, thigh - knee)
                    val back = side < 0
                    sprite("bota", ankle, u, -(thigh - knee) * 0.55f - 45f * p.sit, back = back)
                    sprite("lytko", k, u, -(thigh - knee), back = back)
                    sprite("stehno", hip, u, -thigh, back = back)
                }
                rotate(p.lean * 30f, pivot = Offset(0f, HIP * u)) {
                    drawKutilArm(p, u, back = true)
                    sprite("trup", Offset(0f, breathe * 0.3f), u)
                    // zvednutá ruka jde za hlavu, ať nezakrývá obličej
                    val armBehind = abs(p.armR) > 112f && !p.thumb && !p.plungerOnFace && p.carry != 3 && p.carry != 4
                    if (armBehind) drawKutilArm(p, u, back = false)
                    val head = Offset(HEAD_X * u, HEAD_Y * u + breathe)
                    val nod = 1.5f * sin(t * 1.7f) + if (p.zzz) 10f + 4f * sin(t * 0.8f) else 0f
                    if (p.headgear == 1) {
                        sprite("hlava_closed_sad", head, u * HEAD_K, nod)
                        sprite("kybl_hlava", head, u, nod)
                    } else {
                        sprite(headOfPose(p, t), head, u * HEAD_K, nod)
                        sprite(if (p.capLift <= 0.5f) "cepice" else "vlasy", head, u * HEAD_K, nod)
                    }
                    if (p.wet) for (i in 0 until 3) {
                        val q = (t * 0.7f + i * 0.33f) % 1f
                        drawDrop(Offset(head.x + (i * 6f - 5f) * u, head.y - 6 * u + q * 20 * u), 1.1f * u, 1.3f)
                    }
                    if (p.plungerOnFace) sprite("zvon", Offset(head.x + 41 * u, head.y + 1 * u), u * 0.9f, 90f)
                    if (!armBehind) drawKutilArm(p, u, back = false)
                }
            }
        }
        // létající čepice
        if (p.capLift > 0.5f) sprite("cepice_cela", Offset(HEAD_X * u * p.facing, HEAD_Y * u - p.capLift), u * HEAD_K, p.capSpin, flip = p.facing < 0)
        if (p.carry == 2) sprite("kachna", Offset(17 * u * p.facing, -44 * u), 0.8f * u, flip = p.facing < 0)
        if (p.zzz) for (i in 0 until 3) {
            val q = (t * 0.45f + i / 3f) % 1f
            drawZ(Offset(24 * u + 14 * u * q + i * 2 * u, -74 * u - 34 * u * q), (3f + 3f * q) * u, Color.White.copy(alpha = 0.6f * (1f - q)))
        }
        if (p.dazed > 0.05f) for (i in 0 until 3) {
            val a = t * 5f + i * 2.1f
            drawStar(Offset(HEAD_X * u + 16 * u * cos(a), -90 * u + 5 * u * sin(a)), 3.2f * u, Color(0xFFFFDC82).copy(alpha = 0.9f * p.dazed.coerceIn(0f, 1f)))
        }
    }
}

private fun headOfPose(p: Pose, t: Float): String {
    val eyes = when {
        (t % 3.5f) > 3.38f || p.eyesClosed || p.dazed > 0.5f -> "closed"
        p.wink -> "wink"
        p.lookAtYou -> "you"
        p.grin < -0.4f -> "down"
        else -> "fwd"
    }
    val mouth = if (p.grin > 0.2f) "grin" else if (p.grin < -0.2f) "sad" else "calm"
    return "hlava_${eyes}_$mouth"
}

private fun DrawScope.drawKutilArm(p: Pose, u: Float, back: Boolean) {
    val sh = if (back) Offset(4f * u, -54.2f * u) else Offset(-2.6f * u, -54.6f * u)
    var a = if (back) p.armL else p.armR
    var fa = a + (25f + 35f * abs(a) / 180f) * (if (a >= 0) 1 else -1) // loket se ohýbá víc, když je ruka nahoře
    val thumb = p.thumb && !back
    if (thumb) { a = 32f; fa = 98f }
    // pití: loket dopředu, ruka k puse
    val drink = if (!back && (p.carry == 3 || p.carry == 4)) ((p.armR - 90f) / 75f).coerceIn(0f, 1f) else 0f
    if (drink > 0f) { a = 90f - 28f * drink; fa = 132f + 46f * drink }
    val el = polar(sh, 11 * u, a)
    val wr = polar(el, 12.6f * u, fa)
    if (!back) when {
        thumb || p.plungerOnFace -> {}
        p.plunger -> sprite("zvon", polar(wr, p.plungeDy, fa), u, -fa)
        p.tape -> sprite("paska", wr, u, -fa)
        p.carry == 3 || p.carry == 4 -> {
            // nápoj zůstává rovně, při pití se nakloní k puse
            sprite(if (p.carry == 3) "pivo" else "kafe", wr, u, -70f * drink)
            if (p.carry == 4 && drink < 0.5f) steam(Offset(wr.x + 3.5f * u, wr.y - 9 * u), p.stride / 14f, u)
        }
        !p.noTool -> sprite("hasak", wr, u, -fa - 38f * (1f - abs(a) / 90f).coerceIn(0f, 1f)) // spuštěná ruka drží hasák šikmo přes dlaň
    }
    val hand = if (thumb) "palec" else if (back) "pest_zad" else "pest" // bližší ruka hřbetem k nám
    if (!back) {
        val d = Offset(-1.2f * u, 1.6f * u)
        sprite("${hand}_stin", el + d, u, -fa, alpha = 0.45f)
        sprite("paze_stin", sh + d, u, -a, alpha = 0.45f)
    }
    sprite(hand, el, u, -fa, back = back)
    sprite("paze", sh, u, -a, back = back)
}

private fun DrawScope.steam(o: Offset, t: Float, u: Float) {
    for (i in 0 until 3) {
        val q = (t * 0.45f + i / 3f) % 1f
        val r = (2f + 4f * q) * u
        val c = Offset(o.x + 2.5f * u * sin(t * 2f + i * 2f + q * 3f), o.y - 16 * u * q)
        drawCircle(Brush.radialGradient(listOf(Color.White.copy(alpha = 0.26f * (1f - q)), Color.Transparent), center = c, radius = r), r, c)
    }
}

internal fun DrawScope.drawCarriedLadder(facing: Float, u: Float) =
    sprite("stafle", Offset((-4f - 38f * facing) * u, (-58f + 6f) * u), u * 0.92f, 82f * facing)

internal fun DrawScope.drawLadder(cx: Float, floorY: Float, u: Float) = sprite("stafle", Offset(cx, floorY), u)

internal fun DrawScope.drawToilet(tx: Float, floorY: Float, u: Float) {
    floorShadow(tx, floorY, 34 * u, u)
    sprite("zachod", Offset(tx, floorY), u)
}

/** [s] = px na jednotku (kachnička má tělo ±10 jednotek). */
internal fun DrawScope.drawDuck(c: Offset, s: Float, facing: Float) = sprite("kachna", c, s, flip = facing < 0)

/** Ventil s kolečkem; [spin] ve stupních (kolečko má tři paprsky, 6 natočení po 20°). */
internal fun DrawScope.drawValveSprite(c: Offset, s: Float, spin: Float) {
    val i = (((spin / 20f).toInt() % 6) + 6) % 6
    sprite("ventil$i", c, s)
}

/** Skleněně lesklá louže. */
internal fun DrawScope.glossPuddle(c: Offset, r: Float, u: Float) {
    if (r <= 1f) return
    translate(c.x, c.y) {
        scale(1f, (6f * u / r).coerceAtMost(1f), Offset.Zero) {
            drawCircle(Brush.radialGradient(0f to Color(0x8A2F6FA8), 0.75f to Color(0x7A1D4E80), 0.93f to Color(0x88A9D6F5), 1f to Color.Transparent, center = Offset.Zero, radius = r), r, Offset.Zero)
            drawOval(Brush.verticalGradient(listOf(Color(0x66FFFFFF), Color.Transparent), startY = -r * 0.75f, endY = 0f), Offset(-r * 0.55f, -r * 0.75f), Size(r * 0.8f, r * 0.7f))
        }
    }
}
