package cz.kutil.dochazka.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowLeft
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import cz.kutil.dochazka.core.DayFlag
import cz.kutil.dochazka.core.DaySummary
import cz.kutil.dochazka.core.OverrideType
import cz.kutil.dochazka.core.WorkCalc
import cz.kutil.dochazka.data.ShiftStatus
import java.time.LocalDate
import java.time.YearMonth

/**
 * Kalendář pracovních dnů: měsíční mřížka s tečkami (zelená = práce, modrá = dovolená/nepřítomnost,
 * oranžová = čeká na potvrzení / běžící směna), červená čísla pro víkendy a svátky. Klepnutí na den
 * ukáže jeho intervaly a nabídne úpravu; dovolenou jde zapsat na den i období.
 */
@Composable
fun CalendarScreen(vm: MainViewModel, state: UiState, onOpenDay: (LocalDate) -> Unit) {
    val ym by vm.selectedMonth.collectAsStateWithLifecycle()
    val month = remember(state.shifts, state.overrides, ym) { state.month(ym) }
    val today = Fmt.today()
    var selected by rememberSaveable { mutableStateOf(today.toString()) }
    val sel = runCatching { LocalDate.parse(selected) }.getOrNull()?.takeIf { YearMonth.from(it) == ym } ?: ym.atDay(1)
    var vacationDialog by remember { mutableStateOf(false) }
    val attention = remember(state.pending, state.shifts) {
        val set = HashSet<LocalDate>()
        state.openPending.forEach { set.add(Fmt.zoned(it.effectiveAt).toLocalDate()) }
        state.shifts.filter { it.status == ShiftStatus.OPEN }.forEach { set.add(Fmt.zoned(it.rawStart).toLocalDate()) }
        set
    }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        MetalCard(padding = 10.dp) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = { vm.selectedMonth.value = ym.minusMonths(1) }) {
                    Icon(Icons.AutoMirrored.Filled.KeyboardArrowLeft, contentDescription = "Předchozí měsíc", tint = Ind.text)
                }
                Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(Fmt.month(ym), fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Ind.text)
                }
                IconButton(onClick = { vm.selectedMonth.value = ym.plusMonths(1) }) {
                    Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, contentDescription = "Další měsíc", tint = Ind.text)
                }
            }
            MonthMetrics(month, Modifier.padding(bottom = 4.dp))
            Row(Modifier.fillMaxWidth()) {
                for ((i, d) in listOf("Po", "Út", "St", "Čt", "Pá", "So", "Ne").withIndex()) {
                    Text(
                        d, Modifier.weight(1f), textAlign = TextAlign.Center, fontSize = 12.sp, fontWeight = FontWeight.Bold,
                        color = if (i >= 5) Ind.redLight else Ind.textDim,
                    )
                }
            }
            val offset = ym.atDay(1).dayOfWeek.value - 1
            val cells = offset + ym.lengthOfMonth()
            val rows = (cells + 6) / 7
            for (r in 0 until rows) {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    for (c in 0 until 7) {
                        val n = r * 7 + c - offset + 1
                        if (n < 1 || n > ym.lengthOfMonth()) {
                            Spacer(Modifier.weight(1f).aspectRatio(cellRatio()))
                        } else {
                            val d = month.day(n)
                            DayCell(
                                d = d,
                                isToday = d.date == today,
                                isSelected = d.date == sel,
                                attention = d.date in attention,
                                modifier = Modifier.weight(1f),
                            ) { selected = d.date.toString() }
                        }
                    }
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(14.dp), modifier = Modifier.padding(top = 4.dp)) {
                Legend(Ind.water, "práce")
                Legend(Ind.absence, "nepřítomnost")
                Legend(Ind.orange, "ke kontrole")
            }
        }

        // --- vybraný den ---------------------------------------------------------------------
        val d = month.day(sel.dayOfMonth)
        MetalCard {
            SectionTitle("${Fmt.dowLong(sel).replaceFirstChar { it.uppercase() }} ${Fmt.date(sel)}", iconRes = AppIcons.CALENDAR) {
                Text("${WorkCalc.formatHm(d.minutes)} h", fontSize = 17.sp, fontWeight = FontWeight.Bold, color = Ind.text)
            }
            d.holidayName?.let { Text("Státní svátek: $it", color = Ind.amberText, fontSize = 13.sp) }
            d.override?.let { Text(if (it == OverrideType.DOVOLENA) "Dovolená" else "${it.code} – ${it.label}", color = Ind.absence, fontSize = 14.sp, fontWeight = FontWeight.SemiBold) }
            if (d.pieces.isEmpty() && d.override == null) {
                Text(
                    if (DayFlag.SATURDAY in d.flags || DayFlag.SUNDAY in d.flags || DayFlag.HOLIDAY in d.flags) "Volno." else "Žádný pracovní záznam.",
                    color = Ind.textDim, fontSize = 14.sp,
                )
            }
            if (d.pieces.isNotEmpty()) DayTimeline(d, height = 10.dp, labels = true)
            for (p in d.pieces) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    StatusDot(Ind.water, size = 9.dp)
                    Spacer(Modifier.size(10.dp))
                    Text("${p.startText()} – ${p.endText()}", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = Ind.text, modifier = Modifier.weight(1f))
                    Text("${WorkCalc.formatHm(p.minutes)} h", fontSize = 15.sp, color = Ind.textDim)
                }
            }
            if (d.pieces.isNotEmpty()) {
                Text(
                    "Začátek ${d.pieces.first().startText()} · konec ${d.pieces.last().endText()}" +
                        (if (d.overtimeMinutes > 0) " · přesčas ${WorkCalc.formatHm(d.overtimeMinutes)} h" else ""),
                    fontSize = 13.sp, color = Ind.textDim,
                )
            }
            if (d.workLabels.isNotEmpty()) Text(d.workLabels.joinToString(" · "), color = Ind.amberText, fontSize = 13.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                BigActionButton("Upravit", ActionKind.ACCENT, Modifier.weight(1f), iconRes = AppIcons.EDIT, height = 50.dp) { onOpenDay(sel) }
                BigActionButton("Dovolená", ActionKind.GLASS, Modifier.weight(1f), iconRes = AppIcons.VACATION, height = 50.dp) { vacationDialog = true }
            }
            Text(
                "Nemoc, lékař, náhradní volno a další nepřítomnosti zadáš v detailu dne (Upravit → Označení dne).",
                fontSize = 12.sp, color = Ind.textMuted,
            )
        }
        Spacer(Modifier.height(8.dp))
    }

    if (vacationDialog) {
        VacationDialog(
            initial = sel,
            onDismiss = { vacationDialog = false },
            onApply = { from, to, skipFree, remove ->
                vm.setVacation(from, to, skipFree, remove)
                vacationDialog = false
            },
        )
    }
}

/** Při zvětšeném systémovém písmu jsou políčka vyšší, ať se vejde den i hodiny. */
@Composable
private fun cellRatio(): Float = if (androidx.compose.ui.platform.LocalDensity.current.fontScale > 1.1f) 0.82f else 1f

@Composable
private fun DayCell(d: DaySummary, isToday: Boolean, isSelected: Boolean, attention: Boolean, modifier: Modifier, onClick: () -> Unit) {
    val weekendOrHoliday = d.flags.isNotEmpty()
    val dot = when {
        attention -> Ind.orange
        d.pieces.isNotEmpty() -> Ind.water
        d.override != null -> Ind.absence
        else -> null
    }
    val fg = when {
        isToday -> Color(0xFF06223C)
        d.pieces.isNotEmpty() -> Color.White
        weekendOrHoliday -> Ind.redLight
        else -> Ind.text
    }
    val desc = "${d.date.dayOfMonth}. " + when {
        d.pieces.isNotEmpty() -> "odpracováno ${WorkCalc.formatHm(d.minutes)} hodin"
        d.override != null -> d.override.label
        d.holidayName != null -> "svátek"
        else -> "bez záznamu"
    }
    val shape = RoundedCornerShape(13.dp)
    Box(
        modifier
            .aspectRatio(cellRatio())
            .clip(shape)
            .background(if (d.override != null && d.pieces.isEmpty()) Ind.absence.copy(alpha = 0.20f) else Color.White.copy(alpha = if (weekendOrHoliday) 0.035f else 0.065f))
            // odpracovaný čas = voda; deset hodin naplní den po okraj
            .drawBehind { if (d.minutes > 0) waterFill(Rect(Offset.Zero, size), d.minutes / 600f, seed = d.date.dayOfMonth * 1.7f, strong = isSelected) }
            .border(if (isSelected) 2.dp else 1.dp, if (isSelected) Color.White else if (attention) Ind.orange else if (d.minutes > 0) Color(0x667CCBFF) else Color.White.copy(alpha = 0.08f), shape)
            .clickable(onClick = onClick)
            .semantics { contentDescription = desc },
        contentAlignment = Alignment.Center,
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            // dnešek má číslo v bílém kolečku
            Box(Modifier.then(if (isToday) Modifier.clip(CircleShape).background(Color.White).padding(horizontal = 6.dp) else Modifier)) {
                Text(d.date.dayOfMonth.toString(), fontSize = shrink(16f), lineHeight = shrink(19f), fontWeight = FontWeight.ExtraBold, color = fg)
            }
            if (d.minutes > 0 && !attention) {
                Text(
                    WorkCalc.formatHm(d.minutes), fontSize = shrink(10.5f), lineHeight = shrink(13f), fontWeight = FontWeight.Bold, maxLines = 1,
                    color = if (d.overtimeMinutes > 0) Ind.amberText else Color(0xFFD9F0FF),
                )
            } else Box(Modifier.padding(top = 3.dp).size(6.dp).clip(CircleShape).background(dot ?: Color.Transparent))
        }
    }
}

@Composable
private fun Legend(color: Color, text: String) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        StatusDot(color, size = 8.dp)
        Spacer(Modifier.size(6.dp))
        Text(text, fontSize = 12.sp, color = Ind.textDim)
    }
}
