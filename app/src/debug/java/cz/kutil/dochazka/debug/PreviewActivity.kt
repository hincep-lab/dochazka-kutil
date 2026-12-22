package cz.kutil.dochazka.debug

import android.os.Bundle
import android.widget.LinearLayout
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.ui.Modifier
import cz.kutil.dochazka.data.SettingsEntity
import cz.kutil.dochazka.data.ShiftEntity
import cz.kutil.dochazka.data.ShiftStatus
import cz.kutil.dochazka.ui.DochazkaTheme
import cz.kutil.dochazka.ui.HomeScreen
import cz.kutil.dochazka.ui.MainViewModel
import cz.kutil.dochazka.ui.UiState
import cz.kutil.dochazka.ui.WetBackground
import cz.kutil.dochazka.widget.DochazkaWidget
import cz.kutil.dochazka.widget.QuickStatus

/** adb shell am start -n …/.debug.PreviewActivity --es mode home|work|over|widget */
class PreviewActivity : ComponentActivity() {
    private val vm: MainViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        val mode = intent.getStringExtra("mode") ?: "home"
        val now = System.currentTimeMillis()
        if (mode == "widget") {
            val noon = java.time.LocalDate.now(cz.kutil.dochazka.core.PRAGUE).atTime(12, 0).atZone(cz.kutil.dochazka.core.PRAGUE).toInstant().toEpochMilli()
            val d = resources.displayMetrics.density
            val col = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setBackgroundColor(0xFF2B3A4E.toInt())
                setPadding((20 * d).toInt(), (50 * d).toInt(), (20 * d).toInt(), 0)
            }
            for ((st, h) in listOf(
                QuickStatus(false, "", 312, 0, 0) to 200,
                QuickStatus(true, "07:00", 0, 0, 0, startMs = noon - 4 * 3_600_000L) to 200,
                QuickStatus(true, "03:00", 0, 0, 0, startMs = noon - 9 * 3_600_000L) to 200,
            )) {
                val v = DochazkaWidget.build(this, st, noon).apply(this, col)
                col.addView(v, LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, (h * d).toInt()).apply { bottomMargin = (16 * d).toInt() })
            }
            setContentView(col)
            return
        }
        intent.getStringExtra("act")?.let { n ->
            val act = cz.kutil.dochazka.ui.Act.valueOf(n)
            cz.kutil.dochazka.ui.PlumberDebug.script = { t -> act to (t % act.length) }
        }
        val hours = when (mode) { "work" -> 4.5; "over" -> 9.4; else -> null }
        val shifts = if (hours == null) emptyList() else
            listOf(ShiftEntity(id = 2, rawStart = now - (hours * 3_600_000).toLong(), rawEnd = null, status = ShiftStatus.OPEN))
        val state = UiState(
            loaded = true,
            settings = SettingsEntity(onboardingDone = true, trackingEnabled = true, trackState = if (hours != null) "WORKING" else "HOME"),
            shifts = shifts,
            pending = if (mode == "pending") listOf(cz.kutil.dochazka.data.PendingEventEntity(id = 5, type = "START", eventDetectedAt = now - 9 * 60_000, promptCreatedAt = now - 8 * 60_000)) else emptyList(),
        )
        setContent {
            DochazkaTheme {
                Box(Modifier.fillMaxSize()) {
                    WetBackground()
                    Box(Modifier.statusBarsPadding()) {
                        HomeScreen(vm, state, onOpenDay = {}, onOpenTab = {}, onEndWork = {}, onOpenDiag = {}, startAtEnd = intent.getBooleanExtra("end", false))
                    }
                }
            }
        }
    }
}
