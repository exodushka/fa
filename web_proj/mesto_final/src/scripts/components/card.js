const getTemplate = () => {
  return document
    .getElementById("card-template")
    .content.querySelector(".card")
    .cloneNode(true);
};

const isLikedByUser = (likes, userId) => likes.some((user) => user._id === userId);

export const isCardLiked = (cardElement) => {
  return cardElement
    .querySelector(".card__like-button")
    .classList.contains("card__like-button_is-active");
};

export const updateCardLikes = (cardElement, likes, userId) => {
  const likeButton = cardElement.querySelector(".card__like-button");
  const likeCount = cardElement.querySelector(".card__like-count");

  likeButton.classList.toggle("card__like-button_is-active", isLikedByUser(likes, userId));
  likeCount.textContent = likes.length;
};

export const removeCard = (cardElement) => {
  cardElement.remove();
};

export const createCard = (
  cardData,
  userId,
  { onPreviewPicture, onLikeIcon, onDeleteCard, onInfoClick }
) => {
  const cardElement = getTemplate();
  const cardImage = cardElement.querySelector(".card__image");
  const likeButton = cardElement.querySelector(".card__like-button");
  const deleteButton = cardElement.querySelector(".card__delete-button");
  const infoButton = cardElement.querySelector(".card__control-button_type_info");

  cardImage.src = cardData.link;
  cardImage.alt = cardData.name;
  cardElement.querySelector(".card__title").textContent = cardData.name;
  updateCardLikes(cardElement, cardData.likes, userId);

  if (cardData.owner._id !== userId) {
    deleteButton.remove();
  } else if (onDeleteCard) {
    deleteButton.addEventListener("click", () => onDeleteCard(cardElement, cardData._id));
  }

  if (onLikeIcon) {
    likeButton.addEventListener("click", () => onLikeIcon(cardElement, cardData._id));
  }

  if (onPreviewPicture) {
    cardImage.addEventListener("click", () =>
      onPreviewPicture({ name: cardData.name, link: cardData.link })
    );
  }

  if (onInfoClick) {
    infoButton.addEventListener("click", () => onInfoClick(cardData._id));
  }

  return cardElement;
};
