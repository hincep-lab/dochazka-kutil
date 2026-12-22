package cz.kutil.dochazka.ui

import androidx.annotation.DrawableRes
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.ripple
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.style.TextOverflow
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.repeatOnLifecycle
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.draw.scale
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.ImageShader
import androidx.compose.ui.graphics.ShaderBrush
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.TileMode
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.imageResource
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import cz.kutil.dochazka.R
import kotlinx.coroutines.delay
import kotlin.math.roundToInt

/** Chromové trubky pro Kutilovy scénky – stejné díly jako potrubní okruh (tools/render3d/ramecek.py). */
class PipeImages(val h: ImageBitmap, val v: ImageBitmap, val joint: ImageBitmap)

@Composable
fun rememberPipeImages(): PipeImages {
    val h = ImageBitmap.imageResource(R.drawable.f_rovna_h)
    val v = ImageBitmap.imageResource(R.drawable.f_rovna_v)
    val j = ImageBitmap.imageResource(R.drawable.f_spojka_h)
    return remember(h, v, j) { PipeImages(h, v, j) }
}

// =============================================================================================
// Pozadí a dekorace
// =============================================================================================

/** Mokrý tmavě modrý kov s kapkami vody – pozadí celé aplikace. */
@Composable
fun WetBackground(modifier: Modifier = Modifier) {
    Image(
        painterResource(R.drawable.bg_wet),
        contentDescription = null,
        contentScale = ContentScale.Crop,
        alignment = Alignment.TopCenter,
        modifier = modifier.fillMaxSize(),
    )
}

// =============================================================================================
// Karty
// =============================================================================================

/**
 * Karta ostatních obrazovek – stejné matné sklo jako na Přehledu, aby celá aplikace držela pohromadě.
 */
@Composable
fun SteelCard(
    modifier: Modifier = Modifier,
    padding: Dp = 12.dp,
    onClick: (() -> Unit)? = null,
    content: @Composable ColumnScope.() -> Unit,
) = GlassCard(modifier, padding, onClick, content)

/** Dřívější název – zachován kvůli ostatním obrazovkám. */
@Composable
fun MetalCard(modifier: Modifier = Modifier, padding: Dp = 14.dp, content: @Composable ColumnScope.() -> Unit) =
    SteelCard(modifier, padding, content = content)

/** Ikona nadpisu v zaobleném podkladu – stejná na všech obrazovkách. */
@Composable
fun TitleIcon(@DrawableRes iconRes: Int, tint: Color = Ind.blueLight, size: Dp = 34.dp) {
    Box(
        Modifier.size(size).clip(RoundedCornerShape(size * 0.33f))
            .background(Brush.linearGradient(listOf(tint.copy(alpha = 0.26f), tint.copy(alpha = 0.10f))))
            .border(1.dp, tint.copy(alpha = 0.18f), RoundedCornerShape(size * 0.33f)),
        contentAlignment = Alignment.Center,
    ) { Icon(painterResource(iconRes), null, tint = tint, modifier = Modifier.size(size * 0.56f)) }
}

/** Řádek se stavem: zelená fajfka, nebo červené upozornění. */
@Composable
fun CheckLine(ok: Boolean, text: String, modifier: Modifier = Modifier) {
    val c = if (ok) Ind.greenLight else Ind.redLight
    Row(modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Icon(painterResource(if (ok) R.drawable.ic_check_circle else R.drawable.ic_warning), contentDescription = if (ok) "V pořádku" else "Chybí", tint = c, modifier = Modifier.size(20.dp))
        Spacer(Modifier.width(10.dp))
        Text(text, fontSize = 14.5.sp, lineHeight = 19.sp, fontWeight = FontWeight.Medium, color = if (ok) Ind.text else c)
    }
}

/** Popisek a hodnota pod sebou v jednom řádku karty. */
@Composable
fun InfoLine(label: String, value: String, modifier: Modifier = Modifier) {
    Row(modifier.fillMaxWidth(), verticalAlignment = Alignment.Top) {
        Text(label, fontSize = 14.sp, lineHeight = 19.sp, color = Ind.textMuted, modifier = Modifier.width(64.dp))
        Text(value, fontSize = 14.sp, lineHeight = 19.sp, fontWeight = FontWeight.SemiBold, color = Ind.text, modifier = Modifier.weight(1f))
    }
}

@Composable
fun SectionTitle(text: String, icon: ImageVector? = null, @DrawableRes iconRes: Int? = null, tint: Color = Ind.blueLight, trailing: (@Composable () -> Unit)? = null) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        when {
            iconRes != null -> TitleIcon(iconRes, tint)
            icon != null -> Icon(icon, null, tint = tint, modifier = Modifier.size(22.dp))
        }
        if (icon != null || iconRes != null) Spacer(Modifier.width(10.dp))
        Text(text, fontSize = 17.sp, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.1.sp, color = LocalContentColor.current, modifier = Modifier.weight(1f), maxLines = 2)
        trailing?.invoke()
    }
}

val PanelText = TextStyle(fontFamily = Manrope, fontFeatureSettings = "tnum", shadow = Shadow(Color(0x99000000), androidx.compose.ui.geometry.Offset(0f, 2f), 4f))

// =============================================================================================
// Lesklá tlačítka
// =============================================================================================

enum class ActionKind { GO, STOP, ACCENT, METAL, GLASS }

private class BtnStyle(val from: Color, val to: Color, val glow: Color, val text: Color)

private fun btn(kind: ActionKind) = when (kind) {
    ActionKind.GO -> BtnStyle(Color(0xFF23A26C), Color(0xFF126B46), Color(0xFF0B3D29), Color.White)
    ActionKind.STOP -> BtnStyle(Color(0xFFD5493F), Color(0xFF96222A), Color(0xFF4A0F14), Color.White)
    ActionKind.ACCENT -> BtnStyle(Color(0xFF3FA2EC), Color(0xFF1C62B0), Color(0xFF0A2A4F), Color.White)
    ActionKind.GLASS -> BtnStyle(Color(0x33FFFFFF), Color(0x1FFFFFFF), Color.Transparent, Color.White)
    ActionKind.METAL -> BtnStyle(Color(0xFFF4F7FB), Color(0xFFE4EAF2), Color.Transparent, Color(0xFF0E2547))
}

/** Moderní tlačítko: plynulý přechod barvy, barevná záře, při stisku se mírně zmenší. */
@Composable
fun BigActionButton(
    text: String,
    kind: ActionKind,
    modifier: Modifier = Modifier,
    icon: ImageVector? = null,
    leading: (@Composable () -> Unit)? = null,
    height: Dp = 56.dp,
    enabled: Boolean = true,
    @DrawableRes iconRes: Int? = null,
    onClick: () -> Unit,
) {
    val st = btn(kind)
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(if (pressed) 0.97f else 1f, tween(120), label = "press")
    val shape = RoundedCornerShape(if (height >= 56.dp) 20.dp else 16.dp)
    val glass = kind == ActionKind.GLASS
    val narrow = androidx.compose.ui.platform.LocalConfiguration.current.screenWidthDp < 390
    Box(
        modifier
            .heightIn(min = height)
            .scale(scale)
            .then(
                if (st.glow != Color.Transparent) Modifier.shadow(if (pressed) 2.dp else 10.dp, shape, ambientColor = st.glow, spotColor = st.glow)
                else Modifier,
            )
            .clip(shape)
            .background(Brush.linearGradient(listOf(st.from, st.to)))
            // jemný lesk na horní hraně místo barevné záře
            .border(1.dp, Brush.verticalGradient(listOf(Color.White.copy(alpha = if (glass) 0.24f else 0.38f), Color.White.copy(alpha = if (glass) 0.08f else 0.03f))), shape)
            .clickable(interactionSource = interaction, indication = ripple(color = Color.White), enabled = enabled, onClick = onClick)
            .semantics { role = Role.Button }
            .then(if (enabled) Modifier else Modifier.background(Color(0x88000000))),
        contentAlignment = Alignment.Center,
    ) {
        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(horizontal = if (narrow) 8.dp else 14.dp, vertical = 8.dp)) {
            when {
                leading != null -> {
                    leading()
                    Spacer(Modifier.width(12.dp))
                }
                iconRes != null -> {
                    Icon(painterResource(iconRes), null, tint = st.text, modifier = Modifier.size(20.dp))
                    Spacer(Modifier.width(8.dp))
                }
                icon != null -> {
                    Icon(icon, null, tint = st.text, modifier = Modifier.size(22.dp))
                    Spacer(Modifier.width(8.dp))
                }
            }
            Text(
                text,
                color = st.text,
                fontSize = if (height >= 56.dp) shrink(20f) else if (narrow) shrink(14f) else shrink(15.5f),
                fontWeight = if (height >= 56.dp) FontWeight.ExtraBold else FontWeight.Bold,
                letterSpacing = if (height >= 56.dp) 0.2.sp else 0.sp,
                textAlign = TextAlign.Center,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

/** Hlavní tlačítko v kartách a dialozích: vodní modrá, bílý text, stejné zaoblení jako velká tlačítka. */
@Composable
fun Button(onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, content: @Composable androidx.compose.foundation.layout.RowScope.() -> Unit) =
    androidx.compose.material3.Button(
        onClick = onClick, modifier = modifier.heightIn(min = 46.dp), enabled = enabled, shape = RoundedCornerShape(16.dp),
        colors = androidx.compose.material3.ButtonDefaults.buttonColors(containerColor = Color(0xFF2A83CF), contentColor = Color.White),
        border = androidx.compose.foundation.BorderStroke(1.dp, Color.White.copy(alpha = if (enabled) 0.22f else 0.06f)),
        content = content,
    )

/** Bílé kolečko s červeným čtverečkem (stop) – jako na předloze. */
@Composable
fun StopGlyph() {
    Box(Modifier.size(30.dp).clip(CircleShape).background(Color.White.copy(alpha = 0.95f)), contentAlignment = Alignment.Center) {
        Box(Modifier.size(11.dp).clip(RoundedCornerShape(3.dp)).background(Color(0xFFB02A30)))
    }
}

@Composable
fun PlayGlyph() {
    Box(Modifier.size(30.dp).clip(CircleShape).background(Color.White.copy(alpha = 0.95f)), contentAlignment = Alignment.Center) {
        Icon(painterResource(R.drawable.ic_play_arrow), null, tint = Color(0xFF167A50), modifier = Modifier.size(22.dp))
    }
}

/** Dlaždice rychlé akce: průhledná skleněná plocha, ikona v barevném kolečku, popisek pod ní. */
@Composable
fun QuickTile(text: String, @DrawableRes iconRes: Int, modifier: Modifier = Modifier, onClick: () -> Unit) {
    val shape = RoundedCornerShape(20.dp)
    Column(
        modifier
            .heightIn(min = 84.dp)
            .clip(shape)
            .background(Color.White.copy(alpha = 0.07f))
            .border(1.dp, Color.White.copy(alpha = 0.10f), shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 4.dp, vertical = 10.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Box(
            Modifier.size(40.dp).clip(CircleShape).background(Ind.tonal).border(1.dp, Color.White.copy(alpha = 0.12f), CircleShape),
            contentAlignment = Alignment.Center,
        ) {
            Icon(painterResource(iconRes), null, tint = Ind.blueLight, modifier = Modifier.size(22.dp))
        }
        Spacer(Modifier.height(6.dp))
        val narrow = androidx.compose.ui.platform.LocalConfiguration.current.screenWidthDp < 390
        Text(text, fontSize = if (narrow) shrink(11.5f) else shrink(12.5f), lineHeight = if (narrow) shrink(13.5f) else shrink(14.5f), softWrap = true, fontWeight = FontWeight.SemiBold, color = Color.White, textAlign = TextAlign.Center, maxLines = 2)
    }
}

/**
 * Velikost písma, která při zvětšeném systémovém písmu roste jen mírně – aby se texty v tlačítkách
 * a dlaždicích nevešly „…“ a zároveň zůstaly větší než při běžném nastavení.
 */
@Composable
fun shrink(sp: Float): androidx.compose.ui.unit.TextUnit {
    val fs = LocalDensity.current.fontScale
    return if (fs <= 1.1f) sp.sp else (sp * 1.1f / fs).sp
}

@Composable
fun StatusDot(color: Color, modifier: Modifier = Modifier, size: Dp = 10.dp) {
    Box(modifier.size(size).clip(CircleShape).background(color).border(1.dp, Color.White.copy(alpha = 0.5f), CircleShape))
}

/**
 * Aktuální čas pro živý časovač. Běží jen když je aplikace vidět (šetří baterii); po odemčení
 * a návratu do aplikace se přepočítá okamžitě. Čas se vždy bere z hodin systému, takže
 * odpracovaná doba nezávisí na tom, jak dlouho byla aplikace na pozadí.
 */
@Composable
fun rememberNow(periodMs: Long = 1000L): Long {
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    val owner = LocalLifecycleOwner.current
    LaunchedEffect(periodMs, owner) {
        owner.repeatOnLifecycle(Lifecycle.State.STARTED) {
            while (true) {
                now = System.currentTimeMillis()
                delay(periodMs - now % periodMs + 5)
            }
        }
    }
    return now
}

/** Počítadlo návratů do aplikace – klíč pro znovunačtení stavu ze systému. */
@Composable
fun rememberResumeTick(): Int {
    var tick by remember { mutableIntStateOf(0) }
    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) { tick++ }
    return tick
}

/** Jednotná sada ikon (Material „Round“) pro stejné funkce v celé aplikaci. */
object AppIcons {
    val HOME = R.drawable.ic_home
    val CALENDAR = R.drawable.ic_calendar_month
    val REPORT = R.drawable.ic_description
    val CONFIRM = R.drawable.ic_task_alt
    val MORE = R.drawable.ic_settings
    val DAY_RECORD = R.drawable.ic_edit_note
    val BACKUP = R.drawable.ic_backup
    val SETTINGS = R.drawable.ic_settings
    val TRIP = R.drawable.ic_local_shipping
    val EDIT = R.drawable.ic_edit
    val VACATION = R.drawable.ic_beach_access
}

/** "H:MM:SS" */
fun formatDuration(ms: Long): String {
    val s = (ms / 1000).coerceAtLeast(0)
    return "%d:%02d:%02d".format(s / 3600, (s % 3600) / 60, s % 60)
}

/** "0 h 56 min" */
fun formatHoursMinutes(ms: Long): String {
    val m = (ms / 60_000).coerceAtLeast(0)
    return "${m / 60} h ${"%02d".format(m % 60)} min"
}

/** Údaj v rámečku: velké číslo a pod ním popisek (souhrn měsíce v Kalendáři a Výkazu). */
@Composable
fun MetricTile(value: String, label: String, modifier: Modifier = Modifier, color: Color = Ind.text) {
    val shape = RoundedCornerShape(16.dp)
    Column(
        modifier
            .clip(shape)
            .background(Color.White.copy(alpha = 0.06f))
            .border(1.dp, Color.White.copy(alpha = 0.09f), shape)
            .padding(horizontal = 6.dp, vertical = 10.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(value, fontSize = shrink(22f), lineHeight = shrink(26f), fontWeight = FontWeight.ExtraBold, color = color, style = PanelText, maxLines = 1)
        Text(label, fontSize = shrink(12f), lineHeight = shrink(15f), color = Ind.textDim, textAlign = TextAlign.Center, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

/** Tři hlavní čísla měsíce vedle sebe. */
@Composable
fun MonthMetrics(month: cz.kutil.dochazka.core.MonthSummary, modifier: Modifier = Modifier) {
    val worked = month.days.count { it.pieces.isNotEmpty() }
    Row(modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        MetricTile(cz.kutil.dochazka.core.WorkCalc.formatHm(month.totalMinutes), "hodin celkem", Modifier.weight(1.15f))
        MetricTile(
            cz.kutil.dochazka.core.WorkCalc.formatHm(month.overtimeMinutes), "přesčas", Modifier.weight(1.1f),
            color = if (month.overtimeMinutes > 0) Ind.amberText else Ind.text,
        )
        MetricTile("$worked", "dnů s prací", Modifier.weight(0.9f))
    }
}
