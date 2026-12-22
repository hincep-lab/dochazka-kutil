package cz.kutil.dochazka.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp

/**
 * Průmyslový instalatérský design: tmavě modré mokré pozadí, chromové trubky a armatury,
 * karty z matného tmavého skla na všech obrazovkách, lesklá tlačítka. Zelená = běžící směna, červená = konec.
 * Nemění se podle tapety ani systémového režimu.
 */
object Ind {
    val bgTop = Color(0xFF17304F)
    val bg = Color(0xFF0F1E33)
    val bgDeep = Color(0xFF0A1424)
    val surface = Color(0xFF172840)
    val surfaceHi = Color(0xFF1F3554)
    val outline = Color(0xFF2E4A72)

    val metalLight = Color(0xFFEEF2F6)
    val metalMid = Color(0xFFAEB8C4)
    val metalDark = Color(0xFF66717F)
    val htGray = Color(0xFF9AA3AD)
    val copper = Color(0xFFC7743A)

    val orange = Color(0xFFF59E1B)
    val orangeDeep = Color(0xFFC97508)
    val onOrange = Color(0xFF1F1200)
    val green = Color(0xFF3DCB7C)
    val greenDeep = Color(0xFF1D6A2C)
    val greenLight = Color(0xFF6EE27F)
    val red = Color(0xFFE5483C)
    val redDeep = Color(0xFFA51F17)
    val amber = Color(0xFFF5B841)
    val amberDeep = Color(0xFF8A5A00)
    /** Oranžový text na skleněné kartě. */
    val amberText = Color(0xFFFFC46B)
    val blue = Color(0xFF6DB3FF)
    /** Hlavní barva ovládání: vodní modrá. Oranžová zůstává jen upozorněním a přesčasu. */
    val aqua = Color(0xFF74C5FF)
    /** Odpracovaný čas (hladina vody). */
    val water = Color(0xFF45AAEE)
    /** Nepřítomnosti: dovolená, nemoc, lékař. */
    val absence = Color(0xFFBBA6FF)
    val blueDeep = Color(0xFF2B5F9E)
    /** Tlumené podbarvení ikon. */
    val tonal = Color(0x33689FD6)
    /** Víkendy, svátky a chybové texty na tmavé kartě. */
    val redLight = Color(0xFFFF8F86)
    val blueLight = Color(0xFF9FC5FF)

    // Text na skleněných kartách (většina obsahu).
    val text = Color(0xFFF4F7FB)
    val textDim = Color(0xFFBFCDE0)
    val textMuted = Color(0xFF9DB0C8)

    // Text přímo na TMAVÉM mokrém pozadí.
    val onBg = Color(0xFFF4F7FB)
    val onBgDim = Color(0xFFC3D1E4)
}

private val Scheme = darkColorScheme(
    primary = Ind.aqua,
    onPrimary = Color(0xFF04213B),
    primaryContainer = Color(0xFF123F66),
    onPrimaryContainer = Color(0xFFD3ECFF),
    secondary = Ind.blueLight,
    onSecondary = Color(0xFF06203F),
    secondaryContainer = Ind.surfaceHi,
    onSecondaryContainer = Ind.onBg,
    tertiary = Ind.amber,
    onTertiary = Color(0xFF2A1A00),
    tertiaryContainer = Color(0xFF3D2C08),
    onTertiaryContainer = Color(0xFFFFE2A8),
    error = Color(0xFFFF8A80),
    onError = Color(0xFF3B0907),
    errorContainer = Color(0xFF5C1A15),
    onErrorContainer = Color(0xFFFFDAD5),
    background = Ind.bg,
    onBackground = Ind.onBg,
    surface = Ind.bg,
    onSurface = Ind.onBg,
    surfaceVariant = Ind.surfaceHi,
    onSurfaceVariant = Ind.onBgDim,
    surfaceContainerLowest = Ind.bgDeep,
    surfaceContainerLow = Color(0xFF13243B),
    surfaceContainer = Ind.surface,
    surfaceContainerHigh = Ind.surface,
    surfaceContainerHighest = Ind.surfaceHi,
    outline = Color(0xFF7F97B8),
    outlineVariant = Color(0xFF34507A),
    inverseSurface = Ind.metalLight,
    inverseOnSurface = Ind.bg,
)

/** Moderní písmo Manrope (Google Fonts, licence OFL – tools/fonts/Manrope-OFL.txt), přibalené v aplikaci. */
val Manrope = androidx.compose.ui.text.font.FontFamily(
    androidx.compose.ui.text.font.Font(cz.kutil.dochazka.R.font.manrope_regular, FontWeight.Normal),
    androidx.compose.ui.text.font.Font(cz.kutil.dochazka.R.font.manrope_medium, FontWeight.Medium),
    androidx.compose.ui.text.font.Font(cz.kutil.dochazka.R.font.manrope_semibold, FontWeight.SemiBold),
    androidx.compose.ui.text.font.Font(cz.kutil.dochazka.R.font.manrope_bold, FontWeight.Bold),
    androidx.compose.ui.text.font.Font(cz.kutil.dochazka.R.font.manrope_extrabold, FontWeight.ExtraBold),
    androidx.compose.ui.text.font.Font(cz.kutil.dochazka.R.font.manrope_extrabold, FontWeight.Black),
)

private val Type = Typography().let { t ->
    fun TextStyle.m() = copy(fontFamily = Manrope, letterSpacing = 0.sp)
    t.copy(
        displayLarge = t.displayLarge.m(), displayMedium = t.displayMedium.m(), displaySmall = t.displaySmall.m(),
        headlineLarge = t.headlineLarge.m().copy(fontWeight = FontWeight.ExtraBold),
        headlineMedium = t.headlineMedium.m().copy(fontWeight = FontWeight.ExtraBold),
        headlineSmall = t.headlineSmall.m().copy(fontWeight = FontWeight.Bold),
        titleLarge = t.titleLarge.m().copy(fontWeight = FontWeight.ExtraBold),
        titleMedium = t.titleMedium.m().copy(fontWeight = FontWeight.Bold),
        titleSmall = t.titleSmall.m().copy(fontWeight = FontWeight.Bold),
        bodyLarge = t.bodyLarge.m(), bodyMedium = t.bodyMedium.m(), bodySmall = t.bodySmall.m(),
        labelLarge = TextStyle(fontFamily = Manrope, fontSize = 15.sp, fontWeight = FontWeight.Bold),
        labelMedium = t.labelMedium.m(), labelSmall = t.labelSmall.m(),
    )
}

@Composable
fun DochazkaTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = Scheme, typography = Type) {
        // i texty bez vlastního stylu dostanou moderní písmo
        androidx.compose.material3.ProvideTextStyle(Type.bodyLarge.copy(lineHeight = 1.35.em), content)
    }
}
