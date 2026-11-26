(() => {
  // Los mensajes proceden del resultado del servidor, nunca del clic en Guardar.
  if (!window.Swal) return;
  const nodes = [...document.querySelectorAll('.portal-notification')];
  const queue = nodes.map(node => ({level: node.dataset.notificationLevel, text: node.textContent.trim()}));
  const errors = [...document.querySelectorAll('main .errorlist')]
    .map(node => node.textContent.replace(/\s+/g, ' ').trim()).filter(Boolean);
  if (errors.length && !queue.some(item => item.level === 'error')) {
    queue.push({level: 'error', title: 'Revisa los datos', text: [...new Set(errors)].join(' '), validation: true});
  }
  if (!queue.length) return;
  nodes.forEach(node => { node.hidden = true; });
  const titles = {success: '¡Listo!', error: 'No se pudo completar', warning: 'Atención', info: 'Información'};
  async function showNotifications() {
    for (const item of queue) {
      const icon = Object.hasOwn(titles, item.level) ? item.level : 'info';
      await Swal.fire({
        icon,
        title: item.title || titles[icon],
        text: item.text,
        confirmButtonText: 'Entendido',
        confirmButtonColor: '#087566',
        customClass: {popup: 'portal-dialog', confirmButton: 'btn btn-primary'},
        buttonsStyling: false,
        timer: icon === 'success' ? 4500 : undefined,
        timerProgressBar: icon === 'success',
        allowOutsideClick: icon === 'success' || icon === 'info',
        returnFocus: true,
        heightAuto: false
      });
      if (item.validation) {
        const first = document.querySelector('main [aria-invalid="true"]');
        if (first) first.focus();
      }
    }
  }
  showNotifications().catch(() => nodes.forEach(node => { node.hidden = false; }));
})();
