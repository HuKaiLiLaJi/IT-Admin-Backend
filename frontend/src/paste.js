// Screenshots pasted into a text box become attachment files named by paste time.
export function pastedImages(event) {
  const images = [...(event.clipboardData?.files || [])].filter((file) => file.type.startsWith("image/"));
  if (!images.length) return [];
  // Keep any text pasted alongside (e.g. from Office); only a bare image paste is taken over.
  if (!event.clipboardData.getData("text/plain")) event.preventDefault();
  const stamp = new Date().toLocaleString("sv-SE", { timeZone: "Asia/Shanghai" }).replace(/\D/g, "");
  return images.map((file, index) => {
    const extension = file.type.split("/")[1]?.replace("jpeg", "jpg") || "png";
    const suffix = images.length > 1 ? `-${index + 1}` : "";
    return new File([file], `截图-${stamp}${suffix}.${extension}`, { type: file.type });
  });
}
