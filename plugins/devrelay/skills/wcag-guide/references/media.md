# Media, motion and time limits

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

Load this for video, audio, animation, carousels that move by themselves, live feeds and sessions that expire. Whether captions and descriptions are correct is always for a person to judge.

1.2.1, 1.2.2 and 1.2.3 do not apply to a recording that is itself an alternative to text on the page and is clearly labelled as such.

### 1.2.1 Audio-only and Video-only (Prerecorded) · A

Recorded audio has a transcript. Recorded video without sound has a text alternative or an audio track that tells the same.

### 1.2.2 Captions (Prerecorded) · A

Recorded video with sound has captions, including who speaks and sounds that matter. Automatic captions that nobody corrected are not enough.

### 1.2.3 Audio Description or Media Alternative (Prerecorded) · A

Recorded video has audio description, or a full text version of what is seen and heard.

### 1.2.4 Captions (Live) · AA

Live video with sound has captions.

### 1.2.5 Audio Description (Prerecorded) · AA

Recorded video has audio description. At AA the text version alone is no longer enough. If the soundtrack already says everything that matters on screen, nothing needs adding.

### 1.4.2 Audio Control · A

Sound that starts by itself and lasts over 3 seconds can be paused, stopped or turned down separately from the system volume. Better: never start sound by itself.

### 2.2.1 Timing Adjustable · A

A time limit can be turned off, or adjusted to at least ten times its length, or extended after a warning that leaves at least 20 seconds and a simple action, at least ten times over. Exempt: real-time events, essential limits, and limits over 20 hours.

### 2.2.2 Pause, Stop, Hide · A

Anything that moves, blinks or scrolls by itself for more than 5 seconds beside other content can be paused, stopped or hidden. So can anything that updates by itself, however short. Pausing on hover alone is not enough.

### 2.3.1 Three Flashes or Below Threshold · A

Nothing flashes more than three times in a second, unless it is small or dim enough to be under the flash thresholds. This one can cause seizures: when in doubt, take it out and have a person test it.

## Build it this way

```html
<!-- Good -->
<video controls preload="metadata">
  <source src="/tour.mp4" type="video/mp4">
  <track kind="captions" src="/tour.en.vtt" srclang="en" label="English" default>
</video>
<p><a href="/tour-transcript">Read the transcript of the tour</a></p>
```

```css
/* Good: a best practice, not an A or AA criterion */
@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

`prefers-reduced-motion` does not replace the pause button that 2.2.2 asks for.
