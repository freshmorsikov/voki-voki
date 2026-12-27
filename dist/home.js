const copyEmail = document.querySelector('.copy-email');
const copyLabel = document.querySelector('.copy-label');
const copyStatus = document.querySelector('.copy-status');

copyEmail.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText('test@gmail.com');
    copyEmail.classList.add('is-copied');
    copyLabel.textContent = 'Скопировано';
    copyStatus.textContent = '';
  } catch (error) {
    copyStatus.textContent = 'Не удалось скопировать. Выделите email и скопируйте его вручную.';
  }
});
