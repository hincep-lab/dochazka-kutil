package cz.kutil.dochazka.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.sp
import cz.kutil.dochazka.R
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.PowerManager
import android.provider.Settings
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import cz.kutil.dochazka.track.GeofenceManager
import cz.kutil.dochazka.track.Notifier

data class PermStatus(
    val fine: Boolean,
    val background: Boolean,
    val notifications: Boolean,
    val locationOn: Boolean,
    val batteryUnrestricted: Boolean,
) {
    val trackingReady: Boolean get() = fine && background && locationOn
}

fun readPermStatus(ctx: Context): PermStatus {
    val pm = ctx.getSystemService(Context.POWER_SERVICE) as? PowerManager
    return PermStatus(
        fine = GeofenceManager.hasFine(ctx),
        background = GeofenceManager.hasBackground(ctx),
        notifications = Notifier.canNotify(ctx),
        locationOn = GeofenceManager.locationEnabled(ctx),
        batteryUnrestricted = pm?.isIgnoringBatteryOptimizations(ctx.packageName) ?: false,
    )
}

/** Stav oprávnění, který se znovu načte při každém návratu do aplikace (např. ze systémového nastavení). */
@Composable
fun rememberPermStatus(extraKey: Int = 0): PermStatus {
    val context = LocalContext.current
    var tick by remember { mutableIntStateOf(0) }
    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) { tick++ }
    return remember(tick, extraKey) { readPermStatus(context) }
}

private fun start(ctx: Context, intent: Intent, fallback: Intent? = null) {
    try {
        ctx.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (e: Exception) {
        if (fallback != null) {
            try {
                ctx.startActivity(fallback.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            } catch (e2: Exception) {
                // zařízení nemá odpovídající obrazovku nastavení
            }
        }
    }
}

object SystemScreens {
    private fun appDetails(ctx: Context) =
        Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", ctx.packageName, null))

    fun appSettings(ctx: Context) = start(ctx, appDetails(ctx))

    fun locationSettings(ctx: Context) = start(ctx, Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS), appDetails(ctx))

    fun notificationSettings(ctx: Context) = start(
        ctx,
        Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, ctx.packageName),
        appDetails(ctx),
    )

    fun batterySettings(ctx: Context) = start(ctx, Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS), appDetails(ctx))
}

/**
 * Karta s nadpisem. S [collapsible] je sbalená do jednoho řádku s ikonou a krátkým stavem ([summary])
 * a rozbalí se klepnutím; [openIf] ji rozbalí sama (něco v ní čeká na vyřešení).
 */
@Composable
fun SectionCard(
    title: String,
    modifier: Modifier = Modifier,
    @androidx.annotation.DrawableRes iconRes: Int? = null,
    summary: String? = null,
    summaryColor: Color = Ind.textDim,
    collapsible: Boolean = false,
    openIf: Boolean = false,
    content: @Composable ColumnScope.() -> Unit,
) {
    var expanded by rememberSaveable(title) { mutableStateOf(!collapsible || openIf) }
    LaunchedEffect(openIf) { if (openIf) expanded = true }
    MetalCard(modifier, padding = 10.dp) {
        Row(
            Modifier
                .fillMaxWidth()
                .then(
                    if (collapsible) {
                        Modifier
                            .clip(RoundedCornerShape(14.dp))
                            .clickable(role = Role.Button, onClickLabel = if (expanded) "Sbalit" else "Rozbalit") { expanded = !expanded }
                    } else {
                        Modifier
                    },
                )
                .padding(vertical = 2.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            if (iconRes != null) {
                Box(
                    Modifier.size(40.dp).clip(RoundedCornerShape(13.dp)).background(Brush.linearGradient(listOf(Color(0xFF5AA9FF), Ind.blueDeep))),
                    contentAlignment = Alignment.Center,
                ) { Icon(painterResource(iconRes), null, tint = Color.White, modifier = Modifier.size(22.dp)) }
                Spacer(Modifier.width(12.dp))
            }
            Column(Modifier.weight(1f)) {
                Text(title, fontSize = 16.sp, lineHeight = 20.sp, fontWeight = FontWeight.Bold, color = Ind.text)
                if (summary != null) Text(summary, fontSize = 13.sp, lineHeight = 17.sp, color = summaryColor, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            if (collapsible) {
                Icon(painterResource(R.drawable.ic_chevron_right), null, tint = Ind.textMuted, modifier = Modifier.size(24.dp).rotate(if (expanded) 270f else 90f))
            }
        }
        if (expanded) content()
    }
}
