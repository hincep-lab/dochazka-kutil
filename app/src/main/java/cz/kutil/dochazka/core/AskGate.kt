package cz.kutil.dochazka.core

import java.time.Duration
import java.time.Instant

/**
 * Smí se aplikace zeptat „Začal jsi pracovat?“? Jeden odchod z domova = jeden dotaz.
 * Hranici zóny umí GPS přeskočit i desetkrát za hodinu, proto se další dotaz povolí, až když byl telefon
 * mezitím připojený k domácí Wi-Fi (tedy uživatel byl opravdu doma a znovu odešel).
 */
object AskGate {
    /** Bez nastavené domácí Wi-Fi: jak dlouho musí být telefon zpátky v zóně, aby šlo o skutečný návrat. */
    val STAY_HOME: Duration = Duration.ofMinutes(20)

    /**
     * [lastAsk] = kdy se naposledy ptala (null = od posledního návratu ještě ne), [homeWifiSeen] = kdy byl telefon
     * naposledy na domácí Wi-Fi, [last] = poslední přechod zóny, [wifiConfigured] = je název domácí Wi-Fi nastavený.
     */
    fun mayAsk(at: Instant, lastAsk: Instant?, homeWifiSeen: Instant?, last: LastTransition?, wifiConfigured: Boolean): Boolean = when {
        lastAsk == null -> true
        homeWifiSeen != null && homeWifiSeen.isAfter(lastAsk) -> true
        // Pojistka: první odchod nového dne se zeptá vždy, i kdyby Wi-Fi doma nešla nebo ji Android neprozradil.
        at.atZone(PRAGUE).toLocalDate().isAfter(lastAsk.atZone(PRAGUE).toLocalDate()) -> true
        !wifiConfigured && last != null && !last.exit -> Duration.between(last.at, at) >= STAY_HOME
        else -> false
    }
}
