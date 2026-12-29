const copyEmail = document.querySelector('.copy-email');
const copyLabel = document.querySelector('.copy-label');
const copyStatus = document.querySelector('.copy-status');

copyEmail.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText('test@gmail.com');
    copyLabel.textContent = 'Скопировано';
    copyStatus.textContent = 'Email скопирован.';
  } catch (error) {
    copyLabel.textContent = 'Скопировать email';
    copyStatus.textContent = 'Не удалось скопировать. Выделите email и скопируйте его вручную.';
  }
});
