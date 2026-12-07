// App-wide reactions to rover events: short pop-up messages (toasts) that show
// on whatever screen is open. Loaded once, after app.js, so App.toast exists.
// Screens don't need to do anything for these to work.

(() => {
  // Name of the screen that is open right now ('home', 'monitor', ...), or ''.
  const screenNow = () => (App.current && App.current.name) || '';

  // A photo just came in from the running mission.
  // Only warn about unhealthy plants: healthy ones would be too many messages.
  // On the Monitor screen the user is already watching the live feed, so no toast there.
  Rover.on('photo', ({ session, photo }) => {
    if (!photo || photo.cls !== 'bad') return;
    if (!Settings.get('notifyBad')) return;
    if (screenNow() === 'monitor') return;
    App.toast(t('Unhealthy plant found · Photo {n}', { n: photo.n }), {
      kind: 'bad',
      icon: 'eco',
      img: Photos.thumb(photo),
      onTap: () => App.go('photo', { sid: session.id, pid: photo.id }),
    });
    App.android?.vibrate(40); // a tiny buzz, so you notice it with the phone in your pocket
  });

  // Mission-level news: finished, coming back for battery, stopped.
  Rover.on('notice', what => {
    if (what === 'done') {
      if (!Settings.get('notifyDone')) return;
      // The mission that just ended: the rover still remembers its session id;
      // if not, it is the newest session.
      const m = Rover.state.mission;
      const s = (m && Sessions.get(m.sid)) || Sessions.latest();
      const n = s ? s.photos.length : 0;
      App.toast(t('Mission finished · {n} photos', { n }), {
        kind: 'ok',
        icon: 'task_alt',
        onTap: s ? () => App.go('field', { sid: s.id }) : undefined,
      });
    } else if (what === 'battery') {
      App.toast(t('Battery low – coming back'), { kind: 'warn', icon: 'battery_alert' });
    } else if (what === 'stopped') {
      App.toast(t('Rover stopped'), { kind: 'warn', icon: 'front_hand' });
    }
  });
})();
