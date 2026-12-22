@file:OptIn(ExperimentalMaterial3Api::class)

package cz.kutil.dochazka.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import cz.kutil.dochazka.core.MonthSummary
import cz.kutil.dochazka.R
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.graphics.Color
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.background
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowLeft
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import cz.kutil.dochazka.core.DayFlag
import cz.kutil.dochazka.core.DaySummary
import cz.kutil.dochazka.core.DocxExporter
import cz.kutil.dochazka.core.FormPainter
import cz.kutil.dochazka.core.OverrideType
import cz.kutil.dochazka.core.PRAGUE
import cz.kutil.dochazka.core.WorkCalc
import cz.kutil.dochazka.data.Origin
import cz.kutil.dochazka.data.ShiftEntity
import cz.kutil.dochazka.data.ShiftStatus
import java.time.Instant
import java.time.LocalDate
import java.time.LocalTime
import java.time.YearMonth

const val DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
const val PDF_MIME = "application/pdf"

/** Dny, ve kterých něco čeká na potvrzení: nevyřízený návrh nebo neuzavřená směna. */
private fun unconfirmedDates(state: UiState): Set<LocalDate> {
    val set = HashSet<LocalDate>()
    for (p in state.openPending) set.add(Fmt.zoned(p.eventDetectedAt).toLocalDate())
    for (s in state.shifts) if (s.status == ShiftStatus.OPEN) set.add(Fmt.zoned(s.rawStart).toLocalDate())
    return set
}

@Composable
fun MonthScreen(vm: MainViewModel, state: UiState, onOpenDay: (LocalDate) -> Unit) {
    val ym by vm.selectedMonth.collectAsStateWithLifecycle()
    val month = remember(state.shifts, state.overrides, ym) { state.month(ym) }
    val unconfirmed = remember(state.pending, state.shifts) { unconfirmedDates(state) }
    var onlyUnconfirmed by rememberSaveable { mutableStateOf(false) }
    var exportDialog by remember { mutableStateOf(false) }
    var vacationDialog by remember { mutableStateOf(false) }

    val pdfLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument(PDF_MIME)) { uri ->
        if (uri != null) vm.exportPdf(uri, ym)
    }
    val exportLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument(DOCX_MIME)) { uri ->
        if (uri != null) vm.export(uri, ym)
    }

    val days = if (onlyUnconfirmed) month.days.filter { it.date in unconfirmed } else month.days

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(top = 4.dp, bottom = 12.dp)) {
        item(key = "souhrn") {
            MetalCard(Modifier.padding(horizontal = 16.dp).padding(bottom = 6.dp), padding = 10.dp) {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    IconButton(onClick = { vm.selectedMonth.value = ym.minusMonths(1) }) {
                        Icon(Icons.AutoMirrored.Filled.KeyboardArrowLeft, contentDescription = "Předchozí měsíc")
                    }
                    Text(
                        Fmt.month(ym),
                        // klepnutí na název vrátí aktuální měsíc
                        Modifier.weight(1f).clickable(onClickLabel = "Aktuální měsíc") { vm.selectedMonth.value = YearMonth.now(PRAGUE) },
                        fontSize = 20.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center,
                    )
                    IconButton(onClick = { vm.selectedMonth.value = ym.plusMonths(1) }) {
                        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, contentDescription = "Další měsíc")
                    }
                }
                MonthMetrics(month)
                HoursChart(month)
                val vacationDays = month.days.count { it.override == OverrideType.DOVOLENA }
                if (vacationDays > 0) Text("Dovolená v tomto měsíci: ${cz.kutil.dochazka.core.Czech.days(vacationDays)}", fontSize = 13.sp, color = Ind.blue, fontWeight = FontWeight.SemiBold)
                if (month.openShifts > 0) {
                    Text("Pozor: neuzavřená směna (${month.openShifts}) není v součtu.", color = MaterialTheme.colorScheme.error, fontSize = 13.sp)
                }
                BigActionButton("Export a odeslání", ActionKind.ACCENT, Modifier.fillMaxWidth(), iconRes = AppIcons.REPORT, height = 52.dp) { exportDialog = true }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
                    BigActionButton("Dovolená", ActionKind.GLASS, Modifier.weight(1f), iconRes = AppIcons.VACATION, height = 48.dp) { vacationDialog = true }
                    FilterChip(
                        selected = onlyUnconfirmed,
                        onClick = { onlyUnconfirmed = !onlyUnconfirmed },
                        label = { Text("Nepotvrzené", fontSize = shrink(13f)) },
                    )
                }
            }
        }
        if (days.isEmpty()) {
            item(key = "prazdno") { Text("Žádné dny s chybějícím potvrzením.", Modifier.padding(horizontal = 20.dp, vertical = 12.dp), color = Ind.onBgDim) }
        }
        items(days, key = { it.date.toString() }) { d ->
            DayRow(d, d.date in unconfirmed) { onOpenDay(d.date) }
        }
    }

    if (vacationDialog) {
        val today = Fmt.today()
        VacationDialog(
            initial = if (YearMonth.from(today) == ym) today else ym.atDay(1),
            onDismiss = { vacationDialog = false },
            onApply = { from, to, skipFree, remove ->
                vm.setVacation(from, to, skipFree, remove)
                vacationDialog = false
            },
        )
    }

    if (exportDialog) {
        val overflow = month.days.filter { it.pieces.size > DocxExporter.SLOTS_PER_DAY }
        val pendingInMonth = unconfirmed.count { YearMonth.from(it) == ym }
        AlertDialog(
            onDismissRequest = { exportDialog = false },
            title = { Text("Export – ${Fmt.month(ym)}") },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Docházka se vyplní do kopie původního formuláře (Pavel_ORIGINAL.docx). Originál se nemění.")
                    Text("${state.settings.organization} · ${state.settings.employee}")
                    Text("Celkem: ${WorkCalc.formatHm(month.totalMinutes)} h, z toho přesčas ${WorkCalc.formatHm(month.overtimeMinutes)} h", fontWeight = FontWeight.Bold)
                    if (overflow.isNotEmpty()) {
                        Text(
                            "Dny ${overflow.joinToString(", ") { Fmt.dateShort(it.date) }} mají víc než ${DocxExporter.SLOTS_PER_DAY} výjezdy. " +
                                "Formulář má jen dva páry sloupců, proto budou všechny intervaly těchto dnů vypsané v příloze na druhé straně " +
                                "a u dne bude „viz příloha“. Hodiny jsou započtené celé.",
                            color = MaterialTheme.colorScheme.tertiary,
                        )
                    }
                    if (pendingInMonth > 0 || month.openShifts > 0) {
                        Text(
                            "V měsíci jsou nepotvrzené návrhy nebo neuzavřené směny – do exportu se nedostanou, dokud je nevyřešíš.",
                            color = MaterialTheme.colorScheme.error,
                        )
                    }
                    Text("Odeslat e-mailem", fontWeight = FontWeight.Bold)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = {
                            exportDialog = false
                            vm.shareByEmail(ym)
                        }, modifier = Modifier.weight(1f)) { Text("Word") }
                        Button(onClick = {
                            exportDialog = false
                            vm.shareByEmail(ym, pdf = true)
                        }, modifier = Modifier.weight(1f)) { Text("PDF") }
                    }
                    Text("Uložit do telefonu", fontWeight = FontWeight.Bold)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(onClick = {
                            exportDialog = false
                            exportLauncher.launch(DocxExporter.fileName(ym))
                        }, modifier = Modifier.weight(1f)) { Text("Word") }
                        OutlinedButton(onClick = {
                            exportDialog = false
                            pdfLauncher.launch(FormPainter.fileName(ym))
                        }, modifier = Modifier.weight(1f)) { Text("PDF") }
                    }
                    Text(
                        "Word je vyplněný původní formulář. PDF je jeho věrné překreslení pro tisk a odeslání bez Wordu.",
                        style = MaterialTheme.typography.bodySmall,
                    )
                    Text(
                        "E-mail se otevře ve tvé poštovní aplikaci s přiloženým výkazem; odeslání potvrdíš tam. Příjemce nastavíš v Nastavení.",
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            },
            confirmButton = { TextButton(onClick = { exportDialog = false }) { Text("Zavřít") } },
        )
    }
}

/** Řádek dne: nižší skleněná karta bez vnitřních okrajů, aby barevný proužek seděl na hraně. */
@Composable
private fun DayCard(onClick: () -> Unit, content: @Composable () -> Unit) {
    val shape = RoundedCornerShape(16.dp)
    Box(
        Modifier.fillMaxWidth().clip(shape).background(Color(0xE0122440))
            .border(1.dp, Color.White.copy(alpha = 0.09f), shape).clickable(onClick = onClick),
    ) { content() }
}

/** Sloupcový graf měsíce: zelená = běžná doba, oranžová = přesčas. */
@Composable
private fun HoursChart(month: MonthSummary) {
    if (month.totalMinutes <= 0) return
    val top = maxOf(8 * 60L, month.days.maxOf { it.minutes })
    val desc = "Graf hodin po dnech, nejvíc ${WorkCalc.formatHm(top)}"
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Canvas(Modifier.fillMaxWidth().height(74.dp).padding(top = 6.dp).semantics { contentDescription = desc }) {
            val n = month.days.size
            val gap = 2.5.dp.toPx()
            val w = (size.width - gap * (n - 1)) / n
            val r = CornerRadius(2.dp.toPx())
            // čára osmi hodin
            val y8 = size.height * (1f - 480f / top)
            drawLine(Color.White.copy(alpha = 0.22f), Offset(0f, y8), Offset(size.width, y8), 1.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(8f, 8f)))
            month.days.forEachIndexed { i, d ->
                val x = i * (w + gap)
                val h = size.height * d.minutes / top
                if (d.minutes <= 0) {
                    val stub = 2.dp.toPx()
                    drawRect(if (d.override != null) Ind.blue else Color.White.copy(alpha = 0.16f), Offset(x, size.height - stub), Size(w, stub))
                } else {
                    val over = size.height * d.overtimeMinutes / top
                    drawRoundRect(Ind.green, Offset(x, size.height - h + over), Size(w, h - over), r)
                    if (over > 0) drawRoundRect(Ind.orange, Offset(x, size.height - h), Size(w, over - 1.dp.toPx()), r)
                }
            }
        }
        Row(Modifier.fillMaxWidth()) {
            for (l in listOf("1.", "8.", "15.", "22.", "${month.days.size}.")) {
                val end = l == "${month.days.size}."
                Text(l, Modifier.weight(if (end) month.days.size - 21f else 7f), fontSize = 11.sp, lineHeight = 13.sp, color = Ind.textMuted, textAlign = if (end) TextAlign.End else TextAlign.Start)
            }
        }
        Row(verticalAlignment = Alignment.CenterVertically) {
            StatusDot(Ind.green, size = 8.dp)
            Text("  běžná doba", fontSize = 12.sp, color = Ind.textDim)
            StatusDot(Ind.orange, Modifier.padding(start = 14.dp), size = 8.dp)
            Text("  přesčas", fontSize = 12.sp, color = Ind.textDim)
            Text("čárkovaně 8 h", Modifier.weight(1f), fontSize = 12.sp, color = Ind.textMuted, textAlign = TextAlign.End)
        }
    }
}

@Composable
private fun DayRow(d: DaySummary, unconfirmed: Boolean, onClick: () -> Unit) {
    val special = d.flags.isNotEmpty()
    val bar = when {
        unconfirmed -> Ind.orange
        d.pieces.isNotEmpty() -> Ind.green
        d.override != null -> Ind.blue
        else -> Color.White.copy(alpha = 0.14f)
    }
    Box(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 3.dp)) {
        DayCard(onClick) {
            Row(Modifier.fillMaxWidth().height(IntrinsicSize.Min), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.width(5.dp).fillMaxHeight().background(bar))
                Column(Modifier.width(58.dp).padding(vertical = 8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(Fmt.dowShort(d.date), fontSize = 12.sp, lineHeight = 14.sp, fontWeight = FontWeight.SemiBold, color = if (special) Ind.redLight else Ind.textMuted)
                    Text("${d.date.dayOfMonth}.", fontSize = 21.sp, lineHeight = 25.sp, fontWeight = FontWeight.ExtraBold, color = if (special) Ind.redLight else Ind.text)
                }
                Column(Modifier.weight(1f).padding(vertical = 10.dp)) {
                    if (d.pieces.isEmpty() && d.override == null && !unconfirmed && DayFlag.HOLIDAY !in d.flags) {
                        Text(if (special) "Volno" else "Bez záznamu", fontSize = 14.sp, color = Ind.textMuted)
                    }
                    if (d.pieces.isNotEmpty()) Text(d.pieces.joinToString(",  ") { "${it.startText()}–${it.endText()}" }, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, color = Ind.text)
                    d.override?.let { Text(if (it == OverrideType.DOVOLENA) "Dovolená" else "${it.code} – ${it.label}", fontSize = 14.sp, color = Ind.blue, fontWeight = FontWeight.SemiBold) }
                    if (d.workLabels.isNotEmpty()) {
                        Text(d.workLabels.joinToString(" · "), fontSize = 13.sp, color = Ind.amberText)
                    } else if (DayFlag.HOLIDAY in d.flags) {
                        Text("Svátek: ${d.holidayName}", fontSize = 13.sp, color = Ind.amberText)
                    }
                    if (unconfirmed) Text("Čeká na potvrzení", fontSize = 13.sp, color = Ind.redLight, fontWeight = FontWeight.Bold)
                }
                if (d.minutes > 0) {
                    Text("${WorkCalc.formatHm(d.minutes)} h", fontWeight = FontWeight.ExtraBold, fontSize = 16.sp, color = Ind.text)
                }
                Icon(painterResource(R.drawable.ic_chevron_right), null, tint = Ind.textMuted, modifier = Modifier.padding(horizontal = 6.dp).size(24.dp))
            }
        }
    }
}

// -------------------------------------------------------------------------------------------
// Detail dne
// -------------------------------------------------------------------------------------------

private fun originText(origin: String): String = when (origin) {
    Origin.GEOFENCE -> "potvrzeno z oznámení"
    Origin.DEMO -> "ukázková data"
    else -> "zadáno ručně"
}

@Composable
@Suppress("UNUSED_PARAMETER")
fun DayDetailScreen(vm: MainViewModel, state: UiState, date: LocalDate, onBack: () -> Unit) {
    val month = remember(state.shifts, state.overrides, date) { state.month(YearMonth.from(date)) }
    val day = month.day(date.dayOfMonth)
    val ids = day.pieces.map { it.shiftId }.toSet()
    val shifts = state.shifts.filter { s ->
        s.id in ids || (s.status == ShiftStatus.OPEN && Fmt.zoned(s.rawStart).toLocalDate() == date) ||
            // uzavřené záznamy s nulovou délkou po zaokrouhlení – aby šly opravit nebo smazat
            (s.status == ShiftStatus.CLOSED && Fmt.zoned(s.rawStart).toLocalDate() == date)
    }.distinctBy { it.id }

    var editing by remember { mutableStateOf<ShiftDraft?>(null) }
    var deleting by remember { mutableStateOf<ShiftEntity?>(null) }
    var overrideMenu by remember { mutableStateOf(false) }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            MetricTile(WorkCalc.formatHm(day.minutes), "odpracováno", Modifier.weight(1f))
            MetricTile(WorkCalc.formatHm(day.overtimeMinutes), "přesčas po 15:30", Modifier.weight(1f), color = if (day.overtimeMinutes > 0) Ind.amberText else Ind.text)
        }
        day.holidayName?.let { Text("Státní svátek: $it", color = Ind.amberText) }
        if (day.workLabels.isNotEmpty()) Text(day.workLabels.joinToString(" · "), color = Ind.amberText, fontWeight = FontWeight.Bold)
        if (day.pieces.size > DocxExporter.SLOTS_PER_DAY) {
            Text(
                "Tento den má víc výjezdů, než má formulář sloupců – v exportu bude „viz příloha“ a všechny intervaly na druhé straně.",
                color = MaterialTheme.colorScheme.tertiary,
                style = MaterialTheme.typography.bodySmall,
            )
        }

        if (shifts.isEmpty()) Text("Žádný pracovní záznam.")
        for (s in shifts) {
            val data = s.toData()
            val eff = WorkCalc.effective(data)
            SteelCard(padding = 0.dp) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    if (eff == null) {
                        Text("Běží od ${Fmt.time(WorkCalc.effectiveStart(data))}", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                    } else {
                        val minutes = eff.minutes
                        Text(
                            "${Fmt.time(eff.start)}–${Fmt.time(eff.end)}   (${WorkCalc.formatHm(maxOf(0L, minutes))} h)",
                            fontSize = 18.sp,
                            fontWeight = FontWeight.Bold,
                        )
                        if (minutes <= 0) Text("Po zaokrouhlení má nulovou délku – do výkazu se nepočítá. Oprav časy, nebo záznam smaž.", color = MaterialTheme.colorScheme.error)
                        if (Fmt.zoned(eff.end.toEpochMilli()).toLocalDate() != Fmt.zoned(eff.start.toEpochMilli()).toLocalDate() &&
                            Fmt.zoned(eff.end.toEpochMilli()).toLocalTime() != LocalTime.MIDNIGHT
                        ) {
                            Text("Přechází přes půlnoc – ve výkazu je rozdělený do dvou dnů.", style = MaterialTheme.typography.bodySmall)
                        }
                    }
                    Text(
                        "Zaznamenáno: ${Fmt.dateTime(s.rawStart)}" + (s.rawEnd?.let { " – ${Fmt.dateTime(it)}" } ?: " – běží") +
                            " · ${originText(s.origin)}" + (if (s.editedStart != null || s.editedEnd != null) " · ručně opraveno" else ""),
                        style = MaterialTheme.typography.bodySmall,
                    )
                    if (s.note.isNotBlank()) Text("Poznámka: ${s.note}", style = MaterialTheme.typography.bodySmall)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(onClick = {
                            val start = eff?.start ?: WorkCalc.effectiveStart(data)
                            editing = ShiftDraft(
                                id = s.id,
                                date = Fmt.zoned(start.toEpochMilli()).toLocalDate(),
                                start = Fmt.zoned(start.toEpochMilli()).toLocalTime().withSecond(0).withNano(0),
                                end = eff?.end?.let { Fmt.zoned(it.toEpochMilli()).toLocalTime().withSecond(0).withNano(0) },
                                open = s.status == ShiftStatus.OPEN,
                                note = s.note,
                                rawInfo = "Původně zaznamenáno: ${Fmt.time(s.rawStart)}" + (s.rawEnd?.let { "–${Fmt.time(it)}" } ?: ""),
                            )
                        }) { Text("Opravit čas") }
                        TextButton(onClick = { deleting = s }) { Text("Smazat") }
                    }
                }
            }
        }
        BigActionButton("Přidat interval", ActionKind.ACCENT, Modifier.fillMaxWidth(), iconRes = AppIcons.TRIP, height = 52.dp) {
            editing = ShiftDraft(null, date, LocalTime.of(7, 0), LocalTime.of(15, 30), false, "", null)
        }

        // --- ruční označení dne (bez odpracovaného času) -----------------------------------
        SectionCard("Označení dne", iconRes = AppIcons.VACATION, summary = day.override?.label ?: "Bez označení") {
            Text("Dovolená, nemoc, lékař, náhradní volno apod. Zapisuje se zkratkou z vysvětlivek formuláře a nepřidává žádné hodiny.", style = MaterialTheme.typography.bodySmall)
            Box {
                OutlinedButton(onClick = { overrideMenu = true }) { Text("Změnit označení") }
                DropdownMenu(expanded = overrideMenu, onDismissRequest = { overrideMenu = false }) {
                    DropdownMenuItem(text = { Text("Bez označení") }, onClick = {
                        vm.setOverride(date, null)
                        overrideMenu = false
                    })
                    for (t in OverrideType.entries) {
                        DropdownMenuItem(text = { Text("${t.code} – ${t.label}") }, onClick = {
                            vm.setOverride(date, t)
                            overrideMenu = false
                        })
                    }
                }
            }
        }
    }

    editing?.let { draft ->
        ShiftEditDialog(
            draft = draft,
            others = state.otherIntervals(draft.id),
            onDismiss = { editing = null },
            onSave = { s: Instant, e: Instant?, round: Boolean, note: String ->
                vm.saveShift(draft.id, s, e, round, note)
                editing = null
            },
        )
    }
    deleting?.let { s ->
        ConfirmDialog(
            title = "Smazat záznam?",
            text = "Záznam ${Fmt.dateTime(s.rawStart)}" + (s.rawEnd?.let { " – ${Fmt.time(it)}" } ?: " (běžící směna)") + " bude trvale smazán.",
            confirmLabel = "Smazat",
            onConfirm = {
                vm.deleteShift(s.id)
                deleting = null
            },
            onDismiss = { deleting = null },
        )
    }
}
