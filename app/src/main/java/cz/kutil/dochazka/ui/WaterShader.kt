package cz.kutil.dochazka.ui

import android.graphics.Paint
import android.graphics.RuntimeShader
import android.os.Build
import androidx.annotation.RequiresApi
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.platform.LocalContext
import cz.kutil.dochazka.R
import kotlin.math.sqrt

/**
 * Voda počítaná na grafickém čipu (AGSL, Android 13+): hladina v perspektivě, odlesky, lom světla,
 * dopad kapky i proud. Na starších telefonech zůstává jednodušší kreslení v Water.kt.
 * Shadery: res/raw/water.agsl a rivulet.agsl, náhled na počítači: tools/render3d/water.py.
 */
class WaterFx @RequiresApi(Build.VERSION_CODES.TIRAMISU) constructor(waterSrc: String, rivuletSrc: String) {
    private val water = RuntimeShader(waterSrc)
    private val rivulet = RuntimeShader(rivuletSrc)
    private val paint = Paint()
    private var lastHit = -100f
    private var flowEnd = -100f

    /** [surfPx] = výška hladiny u předního skla, [nxPx] = osa kohoutku. */
    @RequiresApi(Build.VERSION_CODES.TIRAMISU)
    fun drawWater(d: DrawScope, t: Float, surfPx: Float, nxPx: Float, flow: Float, warm: Boolean, animate: Boolean, drip: DripSync?): Unit = with(d) {
        val surf = surfPx / density
        water.setFloatUniform("res", size.width, size.height)
        water.setFloatUniform("den", density)
        water.setFloatUniform("org", 0f, 0f)
        water.setFloatUniform("t", t)
        water.setFloatUniform("surf", surf)
        water.setFloatUniform("flow", if (animate) flow else if (flow > 0.12f) flow else 0f)
        water.setFloatUniform("nx", nxPx / density)
        water.setFloatUniform("warm", if (warm) 1f else 0f)
        water.setFloatUniform("part", 0f)
        water.setFloatUniform("rose", 1f)
        water.setFloatUniform("calm", 0f)
        var since = -1f
        var dropY = -100f
        var form = 0f
        if (animate) {
            if (t < flowEnd) { flowEnd = -100f; lastHit = -100f } // hodiny začaly znovu
            if (flow <= 0.12f) {
                val p = t % DRIP_PERIOD_S
                val hit = FORM + sqrt(2f * (surf - IMPACT_UP - DROP_TOP).coerceAtLeast(0f) / GRAVITY)
                drip?.impactPhase = hit
                when {
                    p < FORM -> form = Math.pow((p / FORM).toDouble(), 0.8).toFloat().coerceAtLeast(0.001f)
                    p < hit -> dropY = DROP_TOP + 0.5f * GRAVITY * (p - FORM) * (p - FORM)
                }
                // kruhy běží dál i během růstu další kapky, dokud samy neodezní
                val h = if (p >= hit) t - p + hit else t - p + hit - DRIP_PERIOD_S
                if (h > flowEnd && h > 0f) lastHit = h
            } else flowEnd = t
            if (t - lastHit < DRIP_PERIOD_S) since = t - lastHit
        }
        water.setFloatUniform("since", since)
        water.setFloatUniform("dropY", dropY)
        water.setFloatUniform("form", form)
        paint.shader = water
        drawIntoCanvas { it.nativeCanvas.drawRect(0f, 0f, size.width, size.height, paint) }
    }

    /** Pramínek po stěně: střed [cx], od [top] do [bottom] (px). */
    @RequiresApi(Build.VERSION_CODES.TIRAMISU)
    fun drawRivulet(d: DrawScope, t: Float, cx: Float, top: Float, bottom: Float, k: Float, seed: Float) =
        rect(d, t, cx - 9 * d.density, top, 18 * d.density, bottom - top, k, 0f, seed)

    /** Mělká louže kolem vpusti. */
    @RequiresApi(Build.VERSION_CODES.TIRAMISU)
    fun drawPuddle(d: DrawScope, t: Float, x: Float, y: Float, w: Float, h: Float, k: Float) = rect(d, t, x, y, w, h, k, 1f, 0f)

    @RequiresApi(Build.VERSION_CODES.TIRAMISU)
    private fun rect(d: DrawScope, t: Float, x: Float, y: Float, w: Float, h: Float, k: Float, kind: Float, seed: Float) {
        if (w < 1f || h < 1f || k <= 0.01f) return
        rivulet.setFloatUniform("res", w, h)
        rivulet.setFloatUniform("den", d.density)
        rivulet.setFloatUniform("t", t)
        rivulet.setFloatUniform("k", k)
        rivulet.setFloatUniform("kind", kind)
        rivulet.setFloatUniform("seed", seed)
        paint.shader = rivulet
        d.drawIntoCanvas {
            val c = it.nativeCanvas
            c.save()
            c.translate(x, y)
            c.drawRect(0f, 0f, w, h, paint)
            c.restore()
        }
    }

    /** Shadery umí jen hardwarově zrychlené plátno; na softwarovém by Android vyhodil výjimku. */
    fun canDraw(d: DrawScope): Boolean {
        var hw = false
        d.drawIntoCanvas { hw = it.nativeCanvas.isHardwareAccelerated }
        return hw
    }

    private companion object {
        const val FORM = 1.7f
        const val GRAVITY = 900f
        const val DROP_TOP = 9.5f
        /** Kapka dopadá doprostřed hladiny, na obrazovce o tolik dp výš než okraj u skla. */
        const val IMPACT_UP = 36f * 0.5f * 0.36f
    }
}

/** null = telefon shadery neumí (Android 12 a starší). Pramínky a panel mají každý svou instanci. */
@Composable
fun rememberWaterFx(): WaterFx? {
    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return null
    val res = LocalContext.current.resources
    return remember {
        runCatching {
            fun raw(id: Int) = res.openRawResource(id).bufferedReader().use { it.readText() }
            WaterFx(raw(R.raw.water), raw(R.raw.rivulet))
        }.getOrNull()
    }
}
